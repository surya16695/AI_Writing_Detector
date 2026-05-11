import json
from urllib import error, request

from config import Config


def _chat(model, text):
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": Config.SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            "stream": False,
            "options": {"temperature": 0},
        }
    )
    req = request.Request(
        url=f"{Config.OLLAMA_URL}/api/chat",
        data=payload.encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with request.urlopen(req, timeout=60) as response:
        body = json.loads(response.read().decode("utf-8"))

    return body.get("message", {}).get("content")


def llm_detect(text):
    analyses = []

    try:
        for model in Config.OLLAMA_MODELS:
            try:
                content = _chat(model, text)
                analyses.append({"model": model, "content": content})
            except Exception as exc:
                analyses.append({"model": model, "error": str(exc)})

        if not analyses:
            return None

        return json.dumps({"analyses": analyses})
    except error.URLError as exc:
        return f"LLM analysis unavailable: could not reach Ollama at {Config.OLLAMA_URL} ({exc.reason})"
    except Exception as exc:
        # Keep the detector working even if the optional local LLM call fails.
        return f"LLM analysis unavailable: {exc}"
