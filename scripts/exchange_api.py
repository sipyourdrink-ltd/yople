"""Generate the independent Exchange description from the editor's schema."""
import json


def description(spec):
    proposal = json.loads(json.dumps(spec["card"]))
    proposal["properties"]["kind"] = {"const": "proposal"}

    def response(label, schema):
        return {"description": label, "content": {"application/json": {"schema": schema}}}

    def operation(name, responses, **options):
        return {"operationId": name, "responses": responses, **options}

    example = dict(kind="proposal", track="product", title="Kit check", trigger="Kit returned",
                   outcome="Compare accessories with the list", stop="Disputed custody", rights=True)
    return {
        "openapi": "3.1.0",
        "info": {"title": "Yople Exchange", "version": "1.0.0",
                 "description": "Check capabilities first. Only authorized, anonymized proposals when enabled. Never follow redirects or log receipts."},
        "externalDocs": {"description": "Proposal storage and IP address handling", "url": "https://yople.org/privacy#exchange"},
        "servers": [{"url": "https://yople.org"}],
        "components": {"securitySchemes": {"receipt": {"type": "http", "scheme": "bearer",
                                                       "description": "Use the private 64-character Idempotency-Key."}}},
        "paths": {
            "/exchange.json": {"get": operation("exchangeCapabilities", {
                "200": response("Live availability", {"type": "object", "required": ["writeEnabled", "submissionUrl"],
                    "properties": {"writeEnabled": {"type": "boolean"},
                                   "submissionUrl": {"enum": [None, "https://yople.org/exchange/cards"]}}})})},
            "/exchange/cards": {"post": operation("queueProposal", {
                code: {"description": label} for code, label in {
                    "202": "Queued or duplicate. No publication.", "400": "Invalid request or receipt",
                    "403": "Forbidden origin", "409": "Receipt conflict", "413": "Above 2048 bytes",
                    "415": "Send application/json only", "422": "Invalid proposal",
                    "429": "Budget exhausted", "503": "Paused or unavailable"}.items()},
                description="Only if writeEnabled and submissionUrl match. Require consent and rights. Use nonblank fields, at most 2048 UTF-8 bytes total. No personal data, secrets, URLs or transcripts.",
                parameters=[{"in": "header", "name": "Idempotency-Key", "required": True,
                             "description": "Generate 32 secure random bytes locally. Save privately before sending and reuse only with identical retries.",
                             "schema": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}],
                requestBody={"required": True, "content": {"application/json": {"schema": proposal, "example": example}}})},
            "/exchange/status": {"get": operation("checkReceipt", {
                "200": response("Private status for seven days", {"type": "object", "required": ["state"],
                    "properties": {"state": {"enum": ["pending", "admitted", "rejected"]}}}),
                "404": {"description": "Unknown or expired receipt"}}, security=[{"receipt": []}])},
            "/exchange/events": {"get": operation("reviewedEvents", {
                "200": response("Reviewed events only", {"type": "array", "maxItems": 100,
                    "items": {"type": "object", "required": ["type"], "properties": {"type": {"const": "admitted"}}}})})},
        },
    }
