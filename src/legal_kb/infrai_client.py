from __future__ import annotations

import time
from typing import Any

import httpx
from openai import OpenAI


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(f"{code}: {detail.get('message', 'request rejected')}")
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.infrai.cc/v1",
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 3,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url.removesuffix("/v1"),
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
            timeout=20.0,
        )
        self._openai = OpenAI(api_key=api_key, base_url=base_url)
        self._max_retries = max_retries

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> Any:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        for attempt in range(self._max_retries + 1):
            response = self._http.request(method=method, url=path, json=payload, headers=headers)
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if response.status_code == 429 and attempt < self._max_retries:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            response.raise_for_status()
            return envelope.get("data")
        raise RuntimeError("retry loop ended unexpectedly")

    def create_collection(self, collection: str, dimension: int) -> Any:
        return self._request(
            "POST",
            "/v1/vector/collection/create",
            {"collection": collection, "dimension": dimension, "metric": "cosine", "metadata": {}},
            idempotency_key=f"collection:{collection}",
        )

    def embed(self, text: str) -> list[float]:
        result = self._openai.embeddings.create(model="text-embedding-3-small", input=text)
        return result.data[0].embedding

    def upsert(self, collection: str, vector_id: str, values: list[float], metadata: dict[str, Any]) -> Any:
        return self._request(
            "POST",
            "/v1/vector/upsert",
            {"collection": collection, "vectors": [{"id": vector_id, "values": values, "metadata": metadata}]},
            idempotency_key=f"matter:{vector_id}",
        )

    def query(self, collection: str, embedding: list[float], top_k: int = 5) -> Any:
        return self._request(
            "POST",
            "/v1/vector/query",
            {"collection": collection, "embedding": embedding, "top_k": top_k, "filter": {}, "include_metadata": True},
        )

    def rerank(self, query: str, candidates: list[str], top_k: int = 3) -> Any:
        return self._request(
            "POST",
            "/v1/ai/rerank",
            {"query": query, "candidates": candidates, "top_k": top_k, "model": "auto"},
        )

    def answer(self, question: str, context: list[str]) -> str:
        joined = "\n\n".join(context)
        response = self._openai.chat.completions.create(
            model="auto",
            messages=[
                {"role": "system", "content": "Answer only from the supplied legal matter context. State when context is insufficient."},
                {"role": "user", "content": f"Context:\n{joined}\n\nQuestion: {question}"},
            ],
        )
        return response.choices[0].message.content or ""

