from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APIStatusError

from legal_kb import legal_bot
from legal_kb.matter_service import MatterService


@pytest.mark.parametrize("status", [401, 429, 500])
@pytest.mark.parametrize("stage", ["intake_embedding", "question_embedding", "chat"])
def test_openai_status_errors_are_mapped(monkeypatch, status, stage):
    upstream = Mock()
    error = APIStatusError(
        "upstream rejected request",
        response=httpx.Response(status, request=httpx.Request("POST", "https://api.infrai.cc/v1/embeddings")),
        body={"code": "TEST_ERROR"},
    )
    if stage == "chat":
        upstream.query.return_value = {"matches": [{"metadata": {"text": "Matter context"}}]}
        upstream.rerank.return_value = {"results": [{"text": "Matter context"}]}
        upstream.answer.side_effect = error
    else:
        upstream.embed.side_effect = error
    monkeypatch.setattr(legal_bot, "build_service", lambda: MatterService(upstream))
    if stage == "intake_embedding":
        path = "/matters/intake"
        payload = {"matter_id": "test", "client_reference": "test", "summary": "test", "deadline": "2026-10-01"}
    else:
        path = "/knowledge/answer"
        payload = {"question": "Which matter needs follow-up?"}
    with TestClient(legal_bot.app) as client:
        response = client.post(path, json=payload)
    assert response.status_code == (status if status < 500 else 502)
    assert response.json()["detail"]["code"] == "TEST_ERROR"
