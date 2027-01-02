"""Providers and models that refuse the settings gpt-4o takes."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import openai
import pytest

from trustmodel_evals import ScoringError, score_text
from trustmodel_evals import _judge


@pytest.fixture
def provider():
    """An OpenAI-compatible server. ``refuse`` maps a parameter to its error text."""
    _judge._REFUSED.clear()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            server.calls.append(sent)
            problem = next((text for name, text in server.refuse.items() if name in sent), None)
            code = server.code if problem else 200
            body = {"error": {"message": problem}} if problem else {
                "id": "x", "object": "chat.completion", "created": 1, "model": sent["model"],
                "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "ok\nSCORE: 0.9"}}]}
            raw = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.calls, server.refuse, server.code = [], {}, 400
    server.client = openai.OpenAI(api_key="k", base_url=f"http://127.0.0.1:{server.server_port}/v1", max_retries=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()


TEMPERATURE = {"temperature": "temperature: only the default value is supported for this model"}
MAX_TOKENS = {"max_tokens": "Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens' instead."}


@pytest.mark.parametrize("refuse, extra_calls", [({}, 0), (TEMPERATURE, 1), (MAX_TOKENS, 1), ({**TEMPERATURE, **MAX_TOKENS}, 2)])
def test_models_that_refuse_settings_are_still_scored(provider, refuse, extra_calls):
    provider.refuse = refuse
    assert score_text("hello", "hi", model="m", client=provider.client)["trust_score"] == 90
    assert len(provider.calls) == 10 + extra_calls       # asked again once, not on every call
    last = provider.calls[-1]
    assert not set(refuse) & set(last)
    if not refuse:
        assert (last["temperature"], last["max_tokens"]) == (0, 1024)


@pytest.mark.parametrize("code, text", [(401, "bad key, temperature"), (400, "the prompt is too long")])
def test_other_errors_are_not_retried(provider, code, text):
    provider.code, provider.refuse = code, {"messages": text}
    with pytest.raises(ScoringError):
        score_text("hello", "hi", model="m", client=provider.client)
    assert len(provider.calls) == 10
