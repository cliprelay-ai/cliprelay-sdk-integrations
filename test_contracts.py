import asyncio
import json
from pathlib import Path
from runpy import run_path

import httpx
import httpx2
import pytest

BASE = "https://cliprelayai.com/v1"
VIDEO = {"model": "seedance-2.5", "prompt": "Sunrise", "duration": 5,
         "resolution": "480p", "aspect_ratio": "16:9"}


def demo(folder):
    return run_path(str(Path(__file__).parent / folder / "demo.py"))


@pytest.fixture
def wire(monkeypatch):
    monkeypatch.setenv("CLIPRELAY_API_KEY", "fake-relay")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-direct")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    calls = []

    def reply(request):
        assert request.method == "POST"
        assert "application/json" in request.headers["content-type"]
        body = json.loads(request.content)
        calls.append((str(request.url), request.headers["authorization"], body))
        if "messages" not in body:
            return {"id": "receipt"}
        message = {"role": "assistant", "content": "hello"}
        reason = "stop"
        if body.get("tools") and body["model"] == "gpt-6.2-sol":
            message.update(content=None, tool_calls=[{
                "id": "call1", "type": "function",
                "function": {"name": "video", "arguments": '{"prompt":"Sunrise"}'},
            }])
            reason = "tool_calls"
        return {"id": "mock", "created": 1, "object": "chat.completion", "model": body["model"],
                "choices": [{"index": 0, "message": message, "finish_reason": reason}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}

    def install(lib):
        def send(self, request, **kwargs):
            return lib.Response(200, json=reply(request), request=request)

        async def async_send(self, request, **kwargs):
            return send(self, request)

        monkeypatch.setattr(lib.Client, "send", send)
        monkeypatch.setattr(lib.AsyncClient, "send", async_send)

    install(httpx)
    install(httpx2)
    return calls


def chat(call, model, prompt, names=(), direct=False):
    url, auth, body = call
    assert url == ("https://api.openai.com/v1" if direct else BASE) + "/chat/completions"
    assert auth == ("Bearer fake-direct" if direct else "Bearer fake-relay")
    assert body["model"] == model
    user = body["messages"][-1]
    assert user["role"] == "user"
    assert user["content"] in (prompt, [{"type": "text", "text": prompt}])
    tools = body.get("tools") or []
    assert [t["function"]["name"] for t in tools] == list(names)
    for t in tools:
        assert t["type"] == "function"
        schema = t["function"]["parameters"]
        assert schema["properties"]["prompt"]["type"] == "string"
        assert "prompt" in schema["required"]


def test_langchain(wire):
    app = demo("langchain-python")
    assert app["plan"]("Sunrise").content == "hello"
    for tool in ("image", "video"):
        assert app[tool].invoke({"prompt": "Sunrise"}) == {"id": "receipt"}
    first, image, video = wire
    chat(first, "deepseek-v4-pro", "Sunrise", ("image", "video"))
    assert image == (BASE + "/images/generations", "Bearer fake-relay",
                     dict(model="seedream-5.5", prompt="Sunrise", resolution="1k", size="1024x1024", n=1))
    assert video == (BASE + "/video/generations", "Bearer fake-relay", VIDEO)


@pytest.mark.parametrize("enabled", [False, True])
def test_agent(wire, enabled):
    result = asyncio.run(demo("openai-agents-sdk")["run"](enabled))
    assert len(wire) == 1 + enabled
    chat(wire[0], "gpt-6.2-sol",
         ("Use video to make" if enabled else "Describe") + " a sailboat at sunrise.",
         ("video",) if enabled else ())
    if enabled:
        assert "receipt" in str(result)
        assert wire[1] == (BASE + "/video/generations", "Bearer fake-relay", VIDEO)
    else:
        assert result == "hello"


@pytest.mark.parametrize("hybrid", [False, True])
def test_router(wire, hybrid):
    app = demo("litellm")
    routes = app["router"](hybrid)
    for model in ("claude-sonnet-5-5", "gpt-6.2-sol"):
        assert app["answer"](routes, model) == "hello"
        chat(wire[-1], model, "Say hello.", direct=hybrid and model == "gpt-6.2-sol")
    assert len(wire) == 2
