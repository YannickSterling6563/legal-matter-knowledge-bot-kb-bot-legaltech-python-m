from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

@dataclass
class MatterIntake:
    matter_id: str
    client_reference: str
    summary: str
    deadline: date
    signed_document_reference: str | None = None


@dataclass
class IntakeResult:
    matter_id: str
    follow_up_required: bool
    follow_up_reason: str | None


@dataclass
class KnowledgeQuestion:
    question: str


@dataclass
class KnowledgeAnswer:
    answer: str
    sources_used: int


class MatterService:
    def __init__(self, client: Any, collection: str = "legal-matters") -> None:
        self.client = client
        self.collection = collection

    def intake(self, matter: MatterIntake, today: date | None = None) -> IntakeResult:
        current_day = today or date.today()
        follow_up = matter.signed_document_reference is None and matter.deadline <= current_day + timedelta(days=3)
        reason = "Signed document delivery is pending near the matter deadline." if follow_up else None
        searchable_text = (
            f"Matter {matter.matter_id}. Client {matter.client_reference}. {matter.summary} "
            f"Deadline {matter.deadline.isoformat()}. Signed document "
            f"{'delivered' if matter.signed_document_reference else 'pending'}."
        )
        self.client.upsert(
            self.collection,
            matter.matter_id,
            self.client.embed(searchable_text),
            {
                "matter_id": matter.matter_id,
                "client_reference": matter.client_reference,
                "text": searchable_text,
                "deadline": matter.deadline.isoformat(),
                "signed_document_reference": matter.signed_document_reference,
                "follow_up_required": follow_up,
            },
        )
        return IntakeResult(matter_id=matter.matter_id, follow_up_required=follow_up, follow_up_reason=reason)

    def ask(self, question: KnowledgeQuestion) -> KnowledgeAnswer:
        raw = self.client.query(self.collection, self.client.embed(question.question), top_k=5)
        matches = raw.get("matches", []) if isinstance(raw, dict) else []
        candidates = [str(item.get("metadata", {}).get("text", "")) for item in matches]
        candidates = [candidate for candidate in candidates if candidate]
        if not candidates:
            return KnowledgeAnswer(answer="No matching matter context was found.", sources_used=0)
        ranked = self.client.rerank(question.question, candidates, top_k=3)
        items = ranked.get("results", []) if isinstance(ranked, dict) else []
        context = [str(item.get("text", "")) for item in items if item.get("text")]
        if not context:
            context = candidates[:3]
        return KnowledgeAnswer(answer=self.client.answer(question.question, context), sources_used=len(context))
