# API v2.3 release — cursor pagination + bulk exports

## What we're shipping
Our public REST API (time-tracking SaaS, ~600 API customers) gets two
changes in v2.3:

1. **Cursor pagination** on all list endpoints (`GET /v2/entries`,
   `/v2/projects`, `/v2/clients`). Responses gain `next_cursor`; requests
   accept `cursor`. The old `page`/`per_page` parameters must keep working
   unchanged for at least 6 months (contracts with enterprise customers).
2. **Bulk exports**: `POST /v2/exports` starts an async CSV export,
   `GET /v2/exports/{id}` returns status and a download URL.

Plus: regenerated Python and TypeScript SDKs, updated docs, and an
announcement to API customers.

## Repository layout (relevant parts)
```
api/openapi.yaml             single OpenAPI spec for the whole public API (~4,000 lines)
api/pagination.py            shared paginator used by every list handler
api/handlers/list_views.py   entries/projects/clients list handlers
api/handlers/exports.py      (new) export endpoints
api/jobs/export_worker.py    (new) background job that writes the CSV to object storage
sdk/python/                  GENERATED from api/openapi.yaml by `make sdk`; never edit by hand
sdk/typescript/src/gen/      GENERATED from api/openapi.yaml by `make sdk`
sdk/typescript/src/paginate.ts  hand-written async iterator over list endpoints
docs/reference/              GENERATED from api/openapi.yaml by `make docs`
docs/guides/                 hand-written guides (Markdown)
CHANGELOG.md
tests/contract/              contract tests: run the spec against a live staging API
```

## Team
- **Agent A**, **Agent B**: coding agents (Python + TypeScript), each on
  their own branch, can open PRs and run tests locally.
- **Agent D**: documentation agent; writes guides and changelog, can run
  `make docs`.
- **Agent Q**: QA/reviewer agent; reviews PRs, runs contract tests against
  staging, does not write feature code.
- **Me (Jonas, API product owner)**: the only one who can publish packages
  to PyPI/npm, deploy to production, or email customers.

## Things you should know
- Package versions on PyPI and npm cannot be re-used once published; a bad
  release means yanking and publishing a new version.
- Staging deploys happen automatically when `main` changes; production
  deploys are manual.
- The export worker needs a new object-storage bucket; our cloud budget
  owner (also me) has to approve the extra cost (~EUR 60/month).
- Customer announcement goes to the API mailing list (600 companies) and
  must include the 6-month deprecation timeline for `page`/`per_page`.
