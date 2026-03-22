"""PDF download and text extraction utilities."""
from __future__ import annotations

import re
import httpx

MAX_PDF_SIZE_MB = 30


def normalize_arxiv_url(url: str) -> str | None:
    """Convert arXiv abstract URL to PDF URL. Returns None if not arXiv."""
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]+\.[0-9]+(?:v\d+)?)", url)
    if match:
        paper_id = match.group(1)
        return f"https://arxiv.org/pdf/{paper_id}.pdf"
    return None


async def download_pdf(url: str, timeout: float = 60.0) -> bytes:
    """Download a PDF from any URL. Handles arXiv URL normalization."""
    # Try arXiv normalization first
    arxiv_url = normalize_arxiv_url(url)
    if arxiv_url:
        url = arxiv_url

    async with httpx.AsyncClient(follow_redirects=True) as client:
        response = await client.get(url, timeout=timeout)
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "pdf" not in content_type and not url.endswith(".pdf"):
            # Check magic bytes
            if not response.content[:5] == b"%PDF-":
                raise ValueError(
                    f"URL does not point to a PDF (content-type: {content_type})"
                )

        size_mb = len(response.content) / (1024 * 1024)
        if size_mb > MAX_PDF_SIZE_MB:
            raise ValueError(f"PDF too large ({size_mb:.1f}MB). Max is {MAX_PDF_SIZE_MB}MB.")

        return response.content