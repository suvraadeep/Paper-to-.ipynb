#!/usr/bin/env python3
"""
Paper to .ipynb — FastAPI Backend
Converts research paper PDFs into executable Jupyter notebooks using Gemini AI.
Multi-provider support: Gemini, Claude, Groq.
"""
from __future__ import annotations

import asyncio
import json
import os
import tempfile
import uuid

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from dotenv import load_dotenv

from pdf_processor import download_pdf, MAX_PDF_SIZE_MB
from notebook_generator import run_pipeline, DEFAULT_MODEL, DEFAULT_PROVIDER
from providers import PROVIDERS
from history import HistoryStore

load_dotenv()

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(title="Paper to .ipynb API", version="2.0", docs_url="/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

TEMP_DIR = tempfile.mkdtemp(prefix="paper2nb_")
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", str(MAX_PDF_SIZE_MB)))
_semaphore = asyncio.Semaphore(3)

history = HistoryStore()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _make_event_stream(
    pdf_bytes: bytes,
    api_key: str,
    job_id: str,
    draft_id: str,
    provider: str = DEFAULT_PROVIDER,
    model: str = DEFAULT_MODEL,
    framework: str = "pytorch",
    difficulty: str = "intermediate",
    compute_mode: str = "cpu",
):
    """Creates an async SSE generator for the pipeline."""

    # Capture analysis metadata for history
    _analysis_meta: dict = {}

    async def event_stream():
        loop = asyncio.get_event_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def on_progress(step, name, detail, extra=None):
            nonlocal _analysis_meta
            # Capture analysis metadata
            if extra and extra.get("type") == "analysis":
                _analysis_meta.update({
                    "title": extra.get("title", ""),
                    "authors": extra.get("authors", ""),
                })
            asyncio.run_coroutine_threadsafe(
                queue.put(("progress", step, name, detail, extra)), loop
            )

        def on_thinking(text):
            asyncio.run_coroutine_threadsafe(
                queue.put(("thinking", text)), loop
            )

        async def run():
            async with _semaphore:
                return await loop.run_in_executor(
                    None,
                    lambda: run_pipeline(
                        pdf_bytes, model, on_progress,
                        api_key=api_key, on_thinking=on_thinking,
                        provider=provider, framework=framework,
                        difficulty=difficulty, compute_mode=compute_mode,
                    ),
                )

        task = asyncio.create_task(run())

        while not task.done():
            try:
                event = await asyncio.wait_for(queue.get(), timeout=1.0)
                if event[0] == "thinking":
                    yield f"event: thinking\ndata: {json.dumps({'text': event[1]})}\n\n"
                    continue

                _, step, name, detail, extra = event
                data = {"step": step, "name": name, "detail": detail}
                if extra:
                    data["extra"] = extra
                yield f"event: progress\ndata: {json.dumps(data)}\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"

        # Drain remaining events
        while not queue.empty():
            event = await queue.get()
            if event[0] == "thinking":
                continue
            _, step, name, detail, extra = event
            data = {"step": step, "name": name, "detail": detail}
            if extra:
                data["extra"] = extra
            yield f"event: progress\ndata: {json.dumps(data)}\n\n"

        try:
            final_bytes, draft_bytes = task.result()

            # Save draft if available
            if draft_bytes:
                draft_path = os.path.join(TEMP_DIR, f"{draft_id}.ipynb")
                with open(draft_path, "wb") as f:
                    f.write(draft_bytes)
                yield f"event: draft_ready\ndata: {json.dumps({'job_id': draft_id, 'size_kb': len(draft_bytes) // 1024})}\n\n"

            # Save final
            output_path = os.path.join(TEMP_DIR, f"{job_id}.ipynb")
            with open(output_path, "wb") as f:
                f.write(final_bytes)

            size_kb = len(final_bytes) // 1024

            # Save to history
            history.add(
                job_id=job_id,
                title=_analysis_meta.get("title", "Untitled"),
                authors=_analysis_meta.get("authors", ""),
                provider=provider,
                model=model,
                framework=framework,
                difficulty=difficulty,
                size_kb=size_kb,
            )

            yield f"event: complete\ndata: {json.dumps({'job_id': job_id, 'size_kb': size_kb})}\n\n"

        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return event_stream


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "message": "Paper to .ipynb API v2",
        "endpoints": {
            "convert_upload": "POST /api/convert",
            "convert_url": "POST /api/convert-url",
            "download": "GET /api/download/{job_id}",
            "providers": "GET /api/providers",
            "history": "GET /api/history",
            "health": "GET /health",
        },
    }


@app.get("/api/providers")
async def get_providers():
    """Return available providers and their models for frontend dropdown population."""
    return PROVIDERS


@app.post("/api/convert")
async def convert_upload(
    file: UploadFile = File(...),
    api_key: str = Form(...),
    provider: str = Form(DEFAULT_PROVIDER),
    model: str = Form(""),
    framework: str = Form("pytorch"),
    difficulty: str = Form("intermediate"),
    compute_mode: str = Form("cpu"),
):
    """Convert an uploaded PDF to a notebook (SSE stream)."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "File must be a PDF")

    api_key = api_key.strip()
    if not api_key:
        raise HTTPException(400, "API key is required")

    provider = provider.strip().lower()
    if provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider: {provider}. Valid: {list(PROVIDERS.keys())}")

    # Default model for the provider if not specified
    if not model.strip():
        model = PROVIDERS[provider]["default"]

    framework = framework.strip().lower() or "pytorch"
    difficulty = difficulty.strip().lower() or "intermediate"
    compute_mode = compute_mode.strip().lower() or "cpu"

    pdf_bytes = await file.read()
    size_mb = len(pdf_bytes) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(413, f"PDF too large ({size_mb:.1f}MB). Max is {MAX_UPLOAD_MB}MB.")

    job_id = uuid.uuid4().hex[:12]
    stream = _make_event_stream(
        pdf_bytes, api_key, job_id, job_id + "_draft",
        provider=provider, model=model, framework=framework, difficulty=difficulty,
        compute_mode=compute_mode,
    )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/convert-url")
async def convert_url(
    url: str = Form(...),
    api_key: str = Form(...),
    provider: str = Form(DEFAULT_PROVIDER),
    model: str = Form(""),
    framework: str = Form("pytorch"),
    difficulty: str = Form("intermediate"),
    compute_mode: str = Form("cpu"),
):
    """Convert a PDF from URL (arXiv, direct link) to a notebook (SSE stream)."""
    api_key = api_key.strip()
    if not api_key:
        raise HTTPException(400, "API key is required")

    url = url.strip()
    if not url:
        raise HTTPException(400, "URL is required")

    provider = provider.strip().lower()
    if provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider: {provider}. Valid: {list(PROVIDERS.keys())}")

    if not model.strip():
        model = PROVIDERS[provider]["default"]

    framework = framework.strip().lower() or "pytorch"
    difficulty = difficulty.strip().lower() or "intermediate"
    compute_mode = compute_mode.strip().lower() or "cpu"

    try:
        pdf_bytes = await download_pdf(url)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(502, f"Failed to download PDF: {str(e)}")

    job_id = uuid.uuid4().hex[:12]
    stream = _make_event_stream(
        pdf_bytes, api_key, job_id, job_id + "_draft",
        provider=provider, model=model, framework=framework, difficulty=difficulty,
        compute_mode=compute_mode,
    )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/download/{job_id}")
async def download(job_id: str, title: str = "generated_notebook"):
    """Download a generated notebook by job ID."""
    if not job_id.replace("_", "").isalnum():
        raise HTTPException(400, "Invalid job ID")
    path = os.path.join(TEMP_DIR, f"{job_id}.ipynb")
    if not os.path.exists(path):
        raise HTTPException(404, "Notebook not found or expired")

    # Sanitize title for filename
    safe_title = "".join(c for c in title if c.isalnum() or c in " -_.,()").strip()
    if not safe_title:
        safe_title = "generated_notebook"
    filename = f"{safe_title}.ipynb"

    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=filename,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@app.get("/api/history")
async def get_history():
    """Return conversion history."""
    return history.get_all()


@app.delete("/api/history/{job_id}")
async def delete_history(job_id: str):
    """Delete a history record."""
    if history.delete_by_id(job_id):
        return {"status": "deleted"}
    raise HTTPException(404, "History record not found")


@app.get("/api/trending")
async def get_trending(period: str = "daily", limit: int = 10):
    """Fetch trending papers from HuggingFace."""
    import httpx as _httpx
    from datetime import datetime, timedelta, timezone

    valid_periods = {"daily", "weekly", "monthly", "all"}
    if period not in valid_periods:
        raise HTTPException(400, f"Invalid period. Valid: {list(valid_periods)}")

    # HuggingFace API has a max of ~50 reliably
    fetch_limit = 50

    try:
        async with _httpx.AsyncClient() as client:
            resp = await client.get(
                "https://huggingface.co/api/daily_papers",
                params={"limit": fetch_limit},
                timeout=15.0,
            )
            resp.raise_for_status()
            papers = resp.json()
    except Exception as e:
        raise HTTPException(502, f"Failed to fetch trending papers: {str(e)}")

    now = datetime.now(timezone.utc)

    # Parse all papers into a standard format
    parsed = []
    for item in papers:
        paper = item.get("paper", {})
        published = item.get("publishedAt", "")
        upvotes = paper.get("upvotes", 0)

        pub_dt = None
        if published:
            try:
                pub_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass

        authors_list = paper.get("authors", [])
        author_names = [a.get("name", "") for a in authors_list[:5]]
        if len(authors_list) > 5:
            author_names.append(f"et al. ({len(authors_list)} authors)")

        parsed.append({
            "id": paper.get("id", ""),
            "title": item.get("title", paper.get("title", "")),
            "summary": item.get("summary", paper.get("summary", "")),
            "ai_summary": paper.get("ai_summary", ""),
            "authors": author_names,
            "publishedAt": published,
            "thumbnail": item.get("thumbnail", ""),
            "upvotes": upvotes,
            "github_stars": paper.get("githubStars", 0),
            "github_url": paper.get("githubRepo", ""),
            "keywords": paper.get("ai_keywords", [])[:4],
            "tags": paper.get("ai_keywords", [])[:4],
            "hf_url": f"https://huggingface.co/papers/{paper.get('id', '')}",
            "pdf_url": f"https://arxiv.org/pdf/{paper.get('id', '')}.pdf",
            "_pub_dt": pub_dt,
            "_upvotes": upvotes,
        })

    # Sort and slice differently per period to show variety
    if period == "daily":
        # Most recent papers
        parsed.sort(key=lambda x: x.get("_pub_dt") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        selected = parsed[:limit]
    elif period == "weekly":
        # Most upvoted papers
        parsed.sort(key=lambda x: x.get("_upvotes", 0), reverse=True)
        selected = parsed[:limit]
    elif period == "monthly":
        # Most upvoted, skip the top ones (different from weekly)
        parsed.sort(key=lambda x: x.get("_upvotes", 0), reverse=True)
        selected = parsed[limit:limit * 2] if len(parsed) > limit else parsed[:limit]
    else:  # "all"
        # Most upvoted, skip even more for different results
        parsed.sort(key=lambda x: x.get("_upvotes", 0), reverse=True)
        offset = limit * 2
        selected = parsed[offset:offset + limit] if len(parsed) > offset else parsed[:limit]

    # Remove internal fields
    results = []
    for item in selected:
        item.pop("_pub_dt", None)
        item.pop("_upvotes", None)
        results.append(item)

    return results



@app.post("/api/create-gist/{job_id}")
async def create_gist(job_id: str):
    """Create a GitHub Gist for opening in Colab."""
    import httpx

    if not job_id.replace("_", "").isalnum():
        raise HTTPException(400, "Invalid job ID")

    path = os.path.join(TEMP_DIR, f"{job_id}.ipynb")
    if not os.path.exists(path):
        raise HTTPException(404, "Notebook not found or expired")

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        raise HTTPException(500, "GITHUB_TOKEN not configured")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.github.com/gists",
            json={
                "description": "Paper to .ipynb — Generated",
                "public": True,
                "files": {"notebook.ipynb": {"content": content}},
            },
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {github_token}",
            },
            timeout=10.0,
        )
        if resp.status_code != 201:
            raise HTTPException(500, f"GitHub API error: {resp.status_code}")

        data = resp.json()
        gist_id = data["id"]
        owner = data["owner"]["login"]
        filename = list(data["files"].keys())[0]
        return {
            "gist_id": gist_id,
            "gist_url": data["html_url"],
            "colab_url": f"https://colab.research.google.com/gist/{owner}/{gist_id}/{filename}",
        }


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)