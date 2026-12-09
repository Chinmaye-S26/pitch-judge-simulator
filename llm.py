"""One small client for several AI providers (no heavy SDKs needed - just `requests`).

Providers: Google Gemini (free key), Groq (free key), Anthropic Claude.
The app also works with NO key at all (offline demo engine), see offline.py.

Model names change often, so for Gemini and Groq the app asks the provider
which models your key can use and picks a good one automatically.
You can also type a model name yourself in the sidebar.
"""
import functools
import json
import re
import time

import requests

PROVIDER_LABELS = {
    "gemini": "Google Gemini (free key)",
    "groq": "Groq (free key)",
    "claude": "Anthropic Claude",
    "offline": "Offline demo (no key needed)",
}

DEFAULT_CLAUDE_MODEL = "claude-haiku-5-5"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
GROQ_BASE = "https://api.groq.com/openai/v1"
CLAUDE_URL = "https://api.anthropic.com/v1/messages"


class LLMError(Exception):
    """Friendly, user-readable error."""


class ModelNotFound(LLMError):
    pass


class QuotaError(LLMError):
    pass


# ----------------------------------------------------------------------------
# HTTP helpers
# ----------------------------------------------------------------------------
def _http(method: str, url: str, **kw):
    kw.setdefault("timeout", 60)
    last = None
    for attempt in range(2):
        try:
            r = requests.request(method, url, **kw)
        except requests.exceptions.RequestException as e:
            last = e
            if attempt == 0:
                time.sleep(1.5)
                continue
            raise LLMError(f"Network problem ({e.__class__.__name__}). Check your internet connection.") from e
        if r.status_code in (500, 502, 503, 504) and attempt == 0:
            time.sleep(2)
            continue
        return r
    raise LLMError(f"Network problem: {last}")


def _err_text(r) -> str:
    try:
        j = r.json()
        if isinstance(j, dict):
            e = j.get("error", j)
            if isinstance(e, dict):
                return str(e.get("message") or e)
            return str(e)
        if isinstance(j, list) and j and isinstance(j[0], dict):
            return str(j[0].get("error", {}).get("message", j[0]))
    except Exception:
        pass
    return (r.text or "")[:200]


def _check(r, who: str) -> None:
    if r.ok:
        return
    msg = _err_text(r)
    code = r.status_code
    low = msg.lower()
    if code in (401, 403) or (code == 400 and "api key" in low):
        raise LLMError(f"{who}: the API key was rejected. Re-check the key you pasted. ({msg[:120]})")
    if code == 404:
        raise ModelNotFound(f"{who}: model not found ({msg[:120]})")
    if code == 429:
        raise QuotaError(f"{who}: rate limit or free quota reached. Wait a minute and try again. ({msg[:120]})")
    raise LLMError(f"{who} error {code}: {msg[:200]}")


# ----------------------------------------------------------------------------
# JSON parsing (models sometimes wrap JSON in ``` fences or add chatter)
# ----------------------------------------------------------------------------
def parse_json(text: str):
    if text is None:
        raise ValueError("empty response")
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        pass
    start, end = t.find("{"), t.rfind("}")
    if start != -1 and end > start:
        return json.loads(t[start : end + 1])
    raise ValueError("The AI did not return valid JSON.")


# ----------------------------------------------------------------------------
# Model discovery
# ----------------------------------------------------------------------------
_BAD_GEMINI = ("tts", "image", "audio", "live", "embedding", "vision", "robotics", "computer", "aqa", "learnlm", "gemma", "imagen", "veo")


@functools.lru_cache(maxsize=8)
def gemini_candidates(key: str) -> tuple:
    r = _http("GET", f"{GEMINI_BASE}/models", params={"pageSize": 200}, headers={"x-goog-api-key": key})
    _check(r, "Gemini")
    ranked = []
    for m in r.json().get("models", []):
        name = (m.get("name") or "").replace("models/", "")
        if "generateContent" not in (m.get("supportedGenerationMethods") or []):
            continue
        low = name.lower()
        if not low.startswith("gemini") or "flash" not in low:
            continue
        if any(bad in low for bad in _BAD_GEMINI):
            continue
        ver = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        version = float(ver.group(1)) if ver else 0.0
        stable = "preview" not in low and "exp" not in low
        lite = "lite" in low
        ranked.append(((stable, version, not lite, -len(low)), name))
    ranked.sort(reverse=True)
    return tuple(n for _, n in ranked[:5]) or ("gemini-flash-latest",)


@functools.lru_cache(maxsize=8)
def groq_candidates(key: str) -> tuple:
    r = _http("GET", f"{GROQ_BASE}/models", headers={"Authorization": f"Bearer {key}"})
    _check(r, "Groq")
    ids = [m.get("id", "") for m in r.json().get("data", [])]
    ids = [i for i in ids if i and not re.search(r"whisper|guard|tts|embed|orpheus|playai|vision", i, re.I)]
    preferred = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant"]
    ordered = [p for p in preferred if p in ids] + [i for i in ids if i not in preferred]
    return tuple(ordered[:5]) or ("llama-3.3-70b-versatile",)


# ----------------------------------------------------------------------------
# Provider calls
# ----------------------------------------------------------------------------
def _gemini_call(key, model, system, user, json_mode, temperature, max_tokens):
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    r = _http(
        "POST",
        f"{GEMINI_BASE}/models/{model}:generateContent",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json=body,
    )
    _check(r, "Gemini")
    cands = r.json().get("candidates") or []
    if not cands:
        raise LLMError("Gemini returned no answer (it may have been blocked).")
    parts = (cands[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if not text.strip():
        raise LLMError("Gemini returned an empty answer.")
    return text


def _groq_call(key, model, system, user, json_mode, temperature, max_tokens):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = _http("POST", f"{GROQ_BASE}/chat/completions", headers={"Authorization": f"Bearer {key}"}, json=body)
    _check(r, "Groq")
    choices = r.json().get("choices") or []
    text = (choices[0].get("message", {}).get("content") if choices else "") or ""
    if not text.strip():
        raise LLMError("Groq returned an empty answer.")
    return text


def _claude_call(key, model, system, user, json_mode, temperature, max_tokens):
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user}],
        "temperature": temperature,
    }
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    r = _http("POST", CLAUDE_URL, headers=headers, json=body)
    if r.status_code == 400 and "temperature" in _err_text(r).lower():
        body.pop("temperature", None)  # some newer models do not accept it
        r = _http("POST", CLAUDE_URL, headers=headers, json=body)
    _check(r, "Claude")
    blocks = r.json().get("content") or []
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    if not text.strip():
        raise LLMError("Claude returned an empty answer.")
    return text


_WORKING_MODEL = {}  # remembers which model worked, so we do not retry broken ones


class LLM:
    def __init__(self, provider: str, key: str, model: str = ""):
        self.provider = provider
        self.key = (key or "").strip()
        self.model = (model or "").strip()
        if provider not in ("gemini", "groq", "claude"):
            raise LLMError("Unknown provider.")
        if not self.key:
            raise LLMError("No API key provided.")

    def _models(self) -> list:
        if self.model and self.model.lower() != "auto":
            return [self.model]
        remembered = _WORKING_MODEL.get((self.provider, self.key))
        if self.provider == "claude":
            names = [DEFAULT_CLAUDE_MODEL]
        elif self.provider == "gemini":
            names = list(gemini_candidates(self.key))
        else:
            names = list(groq_candidates(self.key))
        if remembered and remembered in names:
            names.remove(remembered)
            names.insert(0, remembered)
        return names

    def generate(self, system: str, user: str, json_mode: bool = True, temperature: float = 0.8, max_tokens: int = 3000) -> str:
        fn = {"gemini": _gemini_call, "groq": _groq_call, "claude": _claude_call}[self.provider]
        last = None
        for model in self._models()[:4]:
            try:
                text = fn(self.key, model, system, user, json_mode, temperature, max_tokens)
                _WORKING_MODEL[(self.provider, self.key)] = model
                return text
            except (ModelNotFound, QuotaError) as e:
                last = e  # try the next candidate model
                continue
        raise last or LLMError("No model could answer.")

    @property
    def label(self) -> str:
        model = _WORKING_MODEL.get((self.provider, self.key)) or self.model or "auto"
        return f"{PROVIDER_LABELS[self.provider].split(' (')[0]} · {model}"


def test_connection(provider: str, key: str, model: str = "") -> tuple:
    """Returns (ok: bool, message: str)."""
    try:
        client = LLM(provider, key, model)
        text = client.generate(
            "You are a connection test. Reply with JSON only.",
            'Reply with exactly this JSON: {"ok": true}',
            json_mode=True,
            temperature=0,
            max_tokens=200,
        )
        parse_json(text)
        return True, f"Connected: {client.label}"
    except Exception as e:  # noqa: BLE001 - show any problem to the user
        return False, str(e)
