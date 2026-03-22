"""Multi-provider LLM abstraction — Gemini, Claude, Groq."""
from __future__ import annotations

import base64
import io
import json
import time
from typing import Callable, Optional

import httpx

# ---------------------------------------------------------------------------
# Provider / Model Registry
# ---------------------------------------------------------------------------
PROVIDERS: dict[str, dict] = {
    "gemini": {
        "label": "Google Gemini",
        "models": [
            {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro"},
            {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash"},
            {"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash"},
        ],
        "default": "gemini-2.5-pro",
    },
    "claude": {
        "label": "Anthropic Claude",
        "models": [
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
            {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
            {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
        ],
        "default": "claude-sonnet-4-20250514",
    },
    "groq": {
        "label": "Groq",
        "models": [
            {"id": "llama-3.1-8b-instant", "name": "Llama 3.1 8B Instant"},
            {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B Versatile"},
            {"id": "meta-llama/llama-4-scout-17b-16e-instruct", "name": "Llama 4 Scout 17B"},
            {"id": "moonshotai/kimi-k2-instruct", "name": "Kimi K2 Instruct"},
            {"id": "moonshotai/kimi-k2-instruct-0905", "name": "Kimi K2 Instruct 0905"},
            {"id": "openai/gpt-oss-120b", "name": "GPT-OSS 120B"},
            {"id": "openai/gpt-oss-20b", "name": "GPT-OSS 20B"},
            {"id": "openai/gpt-oss-safeguard-20b", "name": "GPT-OSS Safeguard 20B"},
            {"id": "qwen/qwen3-32b", "name": "Qwen3 32B"},
        ],
        "default": "llama-3.3-70b-versatile",
    },
    "openai": {
        "label": "OpenAI",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
            {"id": "o3-mini", "name": "o3-mini"},
            {"id": "gpt-4.1", "name": "GPT-4.1"},
            {"id": "gpt-4.1-mini", "name": "GPT-4.1 Mini"},
        ],
        "default": "gpt-4o",
    },
}

# ---------------------------------------------------------------------------
# Retry config
# ---------------------------------------------------------------------------
MAX_RETRIES = 3
RETRY_DELAYS = [5, 15, 30]

ThinkingCallback = Callable[[str], None]


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract text from PDF using pdfplumber (lightweight, pure Python)."""
    import pdfplumber

    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


# ---------------------------------------------------------------------------
# Gemini Provider
# ---------------------------------------------------------------------------
def _call_gemini(
    system_prompt: str,
    user_content: list,
    max_tokens: int,
    model: str,
    api_key: str,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)

    if on_thinking:
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=0.7,
            thinking_config=types.ThinkingConfig(
                include_thoughts=True,
                thinking_budget=16384,
            ),
        )
        full_text = ""
        for chunk in client.models.generate_content_stream(
            model=model, contents=user_content, config=config
        ):
            try:
                if chunk.candidates and chunk.candidates[0].content and chunk.candidates[0].content.parts:
                    for part in chunk.candidates[0].content.parts:
                        if getattr(part, "thought", False) and part.text:
                            on_thinking(part.text)
                        elif part.text:
                            full_text += part.text
            except (AttributeError, IndexError):
                if hasattr(chunk, "text") and chunk.text:
                    full_text += chunk.text
        return full_text
    else:
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=0.7,
        )
        response = client.models.generate_content(
            model=model, contents=user_content, config=config
        )
        return response.text


def _prepare_gemini_content(
    user_prompts: list[str],
    pdf_bytes: bytes | None = None,
) -> list:
    """Build Gemini-compatible content list."""
    from google.genai import types

    parts: list = []
    if pdf_bytes:
        parts.append(types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"))
    for p in user_prompts:
        parts.append(p)
    return parts


# ---------------------------------------------------------------------------
# Claude Provider
# ---------------------------------------------------------------------------
def _call_claude(
    system_prompt: str,
    user_prompts: list[str],
    pdf_bytes: bytes | None,
    max_tokens: int,
    model: str,
    api_key: str,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    """Call Anthropic Claude API via httpx."""
    content_blocks: list[dict] = []

    # Add PDF as base64 document if provided
    if pdf_bytes:
        b64 = base64.standard_b64encode(pdf_bytes).decode("ascii")
        content_blocks.append({
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": b64,
            },
        })

    # Add text prompts
    for prompt in user_prompts:
        content_blocks.append({"type": "text", "text": prompt})

    body: dict = {
        "model": model,
        "max_tokens": min(max_tokens, 64000),  # Claude supports up to 64K output
        "system": system_prompt,
        "messages": [{"role": "user", "content": content_blocks}],
        "temperature": 0.7,
    }

    # Enable extended thinking if callback provided
    if on_thinking:
        body["thinking"] = {"type": "enabled", "budget_tokens": 4096}

    with httpx.Client(timeout=300.0) as client:
        resp = client.post(
            "https://api.anthropic.com/v1/messages",
            json=body,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )

    if resp.status_code != 200:
        error_detail = resp.text
        raise RuntimeError(f"Claude API error ({resp.status_code}): {error_detail}")

    data = resp.json()
    result_text = ""
    for block in data.get("content", []):
        if block.get("type") == "thinking" and on_thinking:
            on_thinking(block.get("thinking", ""))
        elif block.get("type") == "text":
            result_text += block.get("text", "")
    return result_text


# ---------------------------------------------------------------------------
# Groq Provider
# ---------------------------------------------------------------------------
def _call_groq(
    system_prompt: str,
    user_prompts: list[str],
    pdf_bytes: bytes | None,
    max_tokens: int,
    model: str,
    api_key: str,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    """Call Groq API (OpenAI-compatible). PDFs are text-extracted first."""
    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    user_parts: list[str] = []
    if pdf_bytes:
        pdf_text = _extract_pdf_text(pdf_bytes)
        user_parts.append(
            f"<research_paper>\n{pdf_text}\n</research_paper>\n\n"
        )
    user_parts.extend(user_prompts)

    messages.append({"role": "user", "content": "".join(user_parts)})

    # Groq has varying max output limits — cap sensibly
    capped_max = min(max_tokens, 32768)

    body = {
        "model": model,
        "messages": messages,
        "max_tokens": capped_max,
        "temperature": 0.7,
    }

    with httpx.Client(timeout=300.0) as client:
        resp = client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=body,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    if resp.status_code != 200:
        error_detail = resp.text
        raise RuntimeError(f"Groq API error ({resp.status_code}): {error_detail}")

    data = resp.json()
    return data["choices"][0]["message"]["content"]


# ---------------------------------------------------------------------------
# OpenAI Provider
# ---------------------------------------------------------------------------
def _call_openai(
    system_prompt: str,
    user_prompts: list[str],
    pdf_bytes: bytes | None,
    max_tokens: int,
    model: str,
    api_key: str,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    """Call OpenAI API. PDFs are text-extracted first."""
    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    user_parts: list[str] = []
    if pdf_bytes:
        pdf_text = _extract_pdf_text(pdf_bytes)
        user_parts.append(
            f"<research_paper>\n{pdf_text}\n</research_paper>\n\n"
        )
    user_parts.extend(user_prompts)

    messages.append({"role": "user", "content": "".join(user_parts)})

    # Cap max tokens for OpenAI models
    capped_max = min(max_tokens, 16384)

    body = {
        "model": model,
        "messages": messages,
        "max_completion_tokens": capped_max,
        "temperature": 0.7,
    }

    with httpx.Client(timeout=300.0) as client:
        resp = client.post(
            "https://api.openai.com/v1/chat/completions",
            json=body,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    if resp.status_code != 200:
        error_detail = resp.text
        raise RuntimeError(f"OpenAI API error ({resp.status_code}): {error_detail}")

    data = resp.json()
    return data["choices"][0]["message"]["content"]


# ---------------------------------------------------------------------------
# Unified Call Interface
# ---------------------------------------------------------------------------
def call_llm(
    provider: str,
    model: str,
    api_key: str,
    system_prompt: str,
    user_prompts: list[str],
    pdf_bytes: bytes | None = None,
    max_tokens: int = 8192,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    """
    Call an LLM via the specified provider.

    Args:
        provider:  "gemini" | "claude" | "groq"
        model:     Model ID string
        api_key:   Provider API key
        system_prompt: System instruction
        user_prompts:  List of text prompts  (the PDF is separate)
        pdf_bytes: Raw PDF bytes (optional)
        max_tokens: Max output tokens
        on_thinking: Optional callback for thinking/reasoning text
    """
    if provider == "gemini":
        content = _prepare_gemini_content(user_prompts, pdf_bytes)
        return _call_gemini(system_prompt, content, max_tokens, model, api_key, on_thinking)
    elif provider == "claude":
        return _call_claude(system_prompt, user_prompts, pdf_bytes, max_tokens, model, api_key, on_thinking)
    elif provider == "groq":
        return _call_groq(system_prompt, user_prompts, pdf_bytes, max_tokens, model, api_key, on_thinking)
    elif provider == "openai":
        return _call_openai(system_prompt, user_prompts, pdf_bytes, max_tokens, model, api_key, on_thinking)
    else:
        raise ValueError(f"Unknown provider: {provider}")


def call_llm_with_retry(
    provider: str,
    model: str,
    api_key: str,
    system_prompt: str,
    user_prompts: list[str],
    pdf_bytes: bytes | None = None,
    max_tokens: int = 8192,
    on_thinking: ThinkingCallback | None = None,
) -> str:
    """call_llm with automatic retry on transient errors."""
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            return call_llm(
                provider, model, api_key, system_prompt,
                user_prompts, pdf_bytes, max_tokens, on_thinking,
            )
        except Exception as e:
            err = str(e).lower()
            # Fail fast on auth errors
            if any(k in err for k in ("api key not valid", "api_key_invalid",
                                       "invalid_argument", "invalid x-api-key",
                                       "authentication", "unauthorized", "401")):
                raise ValueError(
                    "Invalid API key. Please check your API key and try again."
                )
            # Retry on transient errors
            if any(k in err for k in ("429", "rate", "500", "503",
                                       "overloaded", "unavailable")):
                last_error = e
                wait = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                time.sleep(wait)
            else:
                raise
    raise RuntimeError(f"Failed after {MAX_RETRIES} retries. Last error: {last_error}")
