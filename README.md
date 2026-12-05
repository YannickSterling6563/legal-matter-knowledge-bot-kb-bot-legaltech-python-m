# Legal matter intake and knowledge bot

```bash
export INFRAI_API_KEY="your-key"
python -m legal_kb.setup_collection
uvicorn legal_kb.legal_bot:app --reload
```

This small service replaces the request path of an in-house RAG tool: accept a matter, record signed-document delivery state, flag a near deadline, retrieve relevant matter notes, then answer from that context. Infrai supplies retrieval and the answering model through a single `INFRAI_API_KEY` and the same OpenAI-compatible `base_url`, so the second capability does not add another credential.

## Run the request

Install the package in a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
```

Create the collection once with the command at the top, then submit an unsigned matter whose deadline is three days away:

```bash
curl -X POST http://127.0.0.1:8000/matters/intake \
  -H 'Content-Type: application/json' \
  -d '{"matter_id":"MAT-204","client_reference":"CLIENT-88","summary":"Counterparty signature received; client delivery remains pending.","signed_document_reference":null,"deadline":"2026-10-01"}'
```

The response sets `follow_up_required` to `true` and gives the delivery reason. That decision is also stored with the matter vector, making it visible to later knowledge questions.

```bash
curl -X POST http://127.0.0.1:8000/knowledge/answer \
  -H 'Content-Type: application/json' \
  -d '{"question":"Which matter needs signed-document delivery follow-up?"}'
```

The answer is grounded in retrieved matter metadata. The example keeps client references rather than patient or client names; treat summaries as sensitive records and apply your organisation's access and retention controls at the service boundary.

## Verify the decision

The focused test supplies `MAT-204`, no signed-document reference, a deadline of `2026-10-01`, and a fixed current date of `2026-09-28`. It expects follow-up both in the typed response and in the indexed metadata.

```bash
pytest -q
```

## Cut over from in-house RAG

1. Create `legal-matters` with the setup command and confirm its 1536 dimension matches the selected embedding model.
2. Map existing matter IDs to vector IDs. Keep client references pseudonymous.
3. Backfill summaries, deadlines, and signed-delivery state through the intake boundary.
4. Run representative questions against both systems and have matter owners review grounding.
5. Point internal traffic to this service, then watch follow-up decisions and answer sources.

## Roll back

Keep the incumbent index read-only during the review window. To roll back, restore the previous service route and resume writes there from the retained matter IDs. The new collection is independent, so the prior index remains unchanged and available for reconciliation.

The real gotcha is the deadline boundary: this example treats exactly three calendar days as follow-up territory. Replace that rule with jurisdiction-aware business-day calculation before using it for court dates.

## Going to production: Legal Matter Knowledge Bot Kb Bot Legaltech Python M

Above is the happy path. The production checklist: The details below apply to Legal Matter Knowledge Bot Kb Bot Legaltech Python M.

**Account & key**

**Legal Matter Knowledge Bot Kb Bot Legaltech Python M:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Matter Knowledge Bot Kb Bot Legaltech Python M: AI calls & cost**
- **Legal Matter Knowledge Bot Kb Bot Legaltech Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Matter Knowledge Bot Kb Bot Legaltech Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
