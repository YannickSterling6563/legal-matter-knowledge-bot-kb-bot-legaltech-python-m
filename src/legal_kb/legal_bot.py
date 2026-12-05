from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from openai import APIStatusError

from .infrai_client import InfraiClient, InfraiError
from .matter_service import KnowledgeAnswer, KnowledgeQuestion, IntakeResult, MatterIntake, MatterService


def build_service() -> MatterService:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("Set INFRAI_API_KEY before starting the service")
    return MatterService(InfraiClient(api_key=key, base_url="https://api.infrai.cc/v1"))


app = FastAPI(title="Legal matter knowledge bot")


@app.post("/matters/intake", response_model=IntakeResult)
def intake(matter: MatterIntake) -> IntakeResult:
    try:
        return build_service().intake(matter)
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": str(exc)}) from exc
    except APIStatusError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail={"code": exc.code or "UPSTREAM_ERROR", "message": str(exc)}) from exc


@app.post("/knowledge/answer", response_model=KnowledgeAnswer)
def answer(question: KnowledgeQuestion) -> KnowledgeAnswer:
    try:
        return build_service().ask(question)
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": str(exc)}) from exc
    except APIStatusError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail={"code": exc.code or "UPSTREAM_ERROR", "message": str(exc)}) from exc

