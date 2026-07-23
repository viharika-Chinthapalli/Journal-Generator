"""OpenAI-compatible chat API client (OpenRouter or OpenAI)."""

import json
import os
import re

from openai import OpenAI

_DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
_DEFAULT_MODEL = "openai/gpt-4o-mini"


def _client() -> OpenAI:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Add it to backend/.env "
            "(OpenRouter or OpenAI API key)."
        )
    base_url = os.environ.get("OPENAI_BASE_URL", _DEFAULT_BASE_URL).strip() or _DEFAULT_BASE_URL
    return OpenAI(api_key=api_key, base_url=base_url)


def complete_chat(prompt: str, max_tokens: int = 2000) -> str:
    """Groq-style chat completion — fast, single HTTP call."""
    model = os.environ.get("OPENAI_MODEL", _DEFAULT_MODEL).strip() or _DEFAULT_MODEL
    response = _client().chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.3,
    )
    content = response.choices[0].message.content
    if not content or not content.strip():
        raise RuntimeError("LLM returned an empty response")
    return content.strip()


def parse_llm_json(raw: str, label: str = "LLM response"):
    """Parse JSON from an LLM reply, tolerating markdown fences and extra prose."""
    text = (raw or "").strip()
    if not text:
        raise ValueError(f"{label} was empty — the LLM returned no text.")

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text.strip())

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        block = _extract_balanced_json(text)
        if block:
            try:
                return json.loads(block)
            except json.JSONDecodeError:
                pass

    preview = text[:400].replace("\n", " ")
    if _looks_truncated_json(text):
        raise ValueError(
            f"{label} JSON was truncated (response cut off mid-object). "
            "Try again or use a model with a higher output limit."
        )
    raise ValueError(f"{label} was not valid JSON. Preview: {preview}")


def _looks_truncated_json(text: str) -> bool:
    text = text.strip()
    if not text.startswith("{"):
        return False
    return text.count("{") > text.count("}") or not text.endswith("}")


def _extract_balanced_json(text: str) -> str | None:
    """Extract first complete JSON object or array using brace matching."""
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        if start == -1:
            continue
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
    return None
