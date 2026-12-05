from datetime import date
from typing import Any

from legal_kb.matter_service import MatterIntake, MatterService


class RecordingClient:
    def __init__(self) -> None:
        self.metadata: dict[str, Any] = {}

    def embed(self, text: str) -> list[float]:
        return [0.2, 0.4]

    def upsert(self, collection: str, vector_id: str, values: list[float], metadata: dict[str, Any]) -> None:
        self.metadata = metadata

    def query(self, collection: str, embedding: list[float], top_k: int = 5) -> dict[str, Any]:
        return {"matches": []}

    def rerank(self, query: str, candidates: list[str], top_k: int = 3) -> dict[str, Any]:
        return {"results": []}

    def answer(self, question: str, context: list[str]) -> str:
        return ""


def test_unsigned_document_near_deadline_requires_follow_up() -> None:
    client = RecordingClient()
    service = MatterService(client)
    matter = MatterIntake(
        matter_id="MAT-204",
        client_reference="CLIENT-88",
        summary="Counterparty signature received; delivery to the client remains pending.",
        signed_document_reference=None,
        deadline=date(2026, 10, 1),
    )

    result = service.intake(matter, today=date(2026, 9, 28))

    assert result.follow_up_required is True
    assert client.metadata["follow_up_required"] is True
    assert client.metadata["matter_id"] == "MAT-204"

