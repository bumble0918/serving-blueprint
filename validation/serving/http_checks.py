"""HTTP and SSE checks for generated serving systems."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from .common import result


@dataclass
class HttpResponse:
    status: int
    headers: dict[str, str]
    body: bytes
    error: str | None = None


def request(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30,
) -> HttpResponse:
    data = None
    request_headers = {"Accept": "application/json"}
    if headers:
        request_headers.update(headers)
    if payload is not None:
        data = json.dumps(payload).encode()
        request_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=data,
        headers=request_headers,
        method=method,
    )
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=timeout) as response:
            return HttpResponse(response.status, dict(response.headers.items()), response.read())
    except urllib.error.HTTPError as exc:
        return HttpResponse(exc.code, dict(exc.headers.items()), exc.read())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return HttpResponse(0, {}, b"", str(exc))


def check_basic_endpoints(base_url: str, endpoints: dict[str, str], model_name: str) -> list[dict[str, Any]]:
    checks = []
    health = request(base_url, endpoints.get("health", "/health"))
    checks.append(result("http.health", "http", "passed" if health.status == 200 else "failed",
                          expected={"status": 200}, observed={"status": health.status},
                          error=health.error))
    models = request(base_url, endpoints.get("models", "/v1/models"))
    model_ids = []
    if models.status == 200:
        try:
            model_ids = [item["id"] for item in json.loads(models.body)["data"]]
        except (ValueError, KeyError, TypeError):
            pass
    checks.append(result("http.models", "http", "passed" if model_name in model_ids else "failed",
                          expected={"status": 200, "model": model_name},
                          observed={"status": models.status, "models": model_ids}, error=models.error))
    return checks


def check_chat(
    base_url: str,
    endpoints: dict[str, str],
    *,
    stream: bool,
    model_name: str = "validation",
) -> dict[str, Any]:
    path = endpoints.get("chat_completions", "/v1/chat/completions")
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": "validation probe"}],
        "max_tokens": 4,
        "temperature": 0,
        "stream": stream,
    }
    response = request(
        base_url,
        path,
        method="POST",
        payload=payload,
        headers={"Accept": "text/event-stream"} if stream else None,
    )
    check_id = "http.sse" if stream else "http.chat_completion"
    feature = "sse" if stream else "http"
    try:
        if response.status != 200:
            raise ValueError(response.error or f"HTTP {response.status}")
        if stream:
            observed = _stream_content(response)
        else:
            document = json.loads(response.body)
            choice = document["choices"][0]
            content = choice["message"]["content"]
            finish_reason = choice["finish_reason"]
            usage = document["usage"]
            if not isinstance(content, str) or not content:
                raise ValueError("missing generated text")
            if not isinstance(finish_reason, str) or not finish_reason:
                raise ValueError("missing finish_reason")
            counts = [usage[key] for key in ("prompt_tokens", "completion_tokens", "total_tokens")]
            if any(type(count) is not int or count <= 0 for count in counts) or sum(counts[:2]) != counts[2]:
                raise ValueError("invalid token usage")
            observed = {"finish_reason": finish_reason, "usage": usage}
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        return result(check_id, feature, "failed", observed={"status": response.status}, error=exc)
    return result(check_id, feature, "passed", observed={"status": response.status, **observed})


def _stream_content(response):
    content_type = next((value for key, value in response.headers.items() if key.lower() == "content-type"), "")
    if content_type.split(";", 1)[0].strip().lower() != "text/event-stream":
        raise ValueError("expected Content-Type text/event-stream")
    frames = []
    for block in re.split(r"\r?\n\r?\n", response.body.decode("utf-8")):
        lines = [line[5:].lstrip() for line in block.splitlines() if line.startswith("data:")]
        if lines:
            frames.append("\n".join(lines))
    if not frames or frames[-1] != "[DONE]":
        raise ValueError("missing SSE terminator")
    emitted_text = False
    finished = False
    for frame in frames[:-1]:
        document = json.loads(frame)
        if "error" in document:
            raise ValueError("SSE error response")
        for choice in document["choices"]:
            text = choice["delta"].get("content")
            if text is not None and not isinstance(text, str):
                raise ValueError("invalid SSE text delta")
            emitted_text |= bool(text)
            finish_reason = choice.get("finish_reason")
            finished |= isinstance(finish_reason, str) and bool(finish_reason)
    if not emitted_text or not finished:
        raise ValueError("expected text delta and finish_reason before SSE terminator")
    return {"data_events": len(frames), "finished": True}


def check_repeated_prefix(
    base_url: str,
    endpoints: dict[str, str],
    *,
    model_name: str,
) -> dict[str, Any]:
    prefix = "repeatable prefix " * 24
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prefix + "request"}],
        "max_tokens": 2,
        "temperature": 0,
        "stream": False,
    }
    first = request(
        base_url,
        endpoints.get("chat_completions", "/v1/chat/completions"),
        method="POST",
        payload=payload,
    )
    second = request(
        base_url,
        endpoints.get("chat_completions", "/v1/chat/completions"),
        method="POST",
        payload=payload,
    )
    valid = first.status == 200 and second.status == 200
    return result(
        "http.repeated_prefix",
        "prefix-caching",
        "passed" if valid else "failed",
        expected={"two_successful_requests_with_shared_prefix": True},
        observed={"first_status": first.status, "second_status": second.status},
        error=first.error or second.error or "repeated-prefix probe failed" if not valid else None,
    )
