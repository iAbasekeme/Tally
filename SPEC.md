# Tally Architecture Spec

## Overview

Tally is an idempotent double-entry ledger API built with Flask. It takes payment events from providers (Paystack first, Stripe second), turns each into balanced journal entries, and works out every balance from those entries. Nothing is double-posted, however many times a webhook arrives.

### Goals
- **Correctness**: every journal entry balances, postings can't be changed, and a retried request or webhook never posts twice.
- **Auditability**: any balance can be explained line by line, as of any point in time.
- **Async processing**: webhooks are acknowledged in under 200 ms, and the ledger work happens in background workers.
- **Production shape**: Dockerized, tested against real Postgres, deployed on AWS.

### Non-goals (v1)
- Moving real money or holding funds. Provider sandbox/test mode only.
- Currency conversion. An account has one currency, and an entry balances per currency.
- A frontend. API plus OpenAPI docs only.

**Example use case**: a wallet platform. Customers fund wallets through Paystack, the provider deducts a fee, and Tally records who owes what.

## Tech Stack

| Concern | Choice | Why |
| :--- | :--- | :--- |
| Language | Python 3.12 | Current stable, good typing support |
| Web framework | Flask 3 (app factory + blueprints) | The role's showcase framework |
| ORM | SQLAlchemy 2.0 (typed `Mapped[]` style) | Industry standard, explicit sessions and transactions |
| Migrations | Alembic via Flask-Migrate | Versioned schema, hand-written constraints and triggers |
| Validation + OpenAPI | `flask-smorest` + `marshmallow` | Request/response schemas generate the OpenAPI docs |
| Database | PostgreSQL 16 | Constraints, row locks, `ON CONFLICT`, JSONB, triggers |
| Background jobs | Celery 5 + Celery beat | Async webhook processing, retries, scheduled reconciliation |
| Broker / cache | Redis 7 locally; SQS on AWS (config switch) | Shows the AWS-native option |
| HTTP client | `httpx` | Provider API calls with timeouts |
| App server | Gunicorn | Production WSGI |
| Logging | `structlog` (JSON) | Request IDs, readable in CloudWatch |
| Testing | `pytest`, `factory_boy`, `hypothesis` | Integration and property-based tests |
| Quality | `ruff`, `mypy`, `pre-commit` | Lint, format, type-check |
| Packaging | `uv` + `pyproject.toml` | Fast, reproducible installs |
| Containers / CI | Docker, Docker Compose, GitHub Actions | One-command local setup and CI |
| Cloud | AWS ECS Fargate, RDS, SQS, Secrets Manager, CloudWatch, ECR | Covers the AWS nice-to-have |

## Domain Model and Invariants

The database is the final authority. Every rule below is enforced by a Postgres constraint or trigger, not only in Python. All money is a `BIGINT` in minor units (kobo, cents). Never a float.

### Invariants
1. An entry has at least 2 postings, and for each currency the debits equal the credits. Enforced by a `DEFERRABLE INITIALLY DEFERRED` constraint trigger that checks at commit.
2. Postings and journal entries are immutable. A trigger rejects `UPDATE` and `DELETE`. Corrections are made only by reversal entries.
3. One idempotency key produces at most one journal entry (`UNIQUE`).
4. One provider event is stored once (`UNIQUE (provider, provider_event_id)`).
5. A posting's currency matches its account's currency (trigger).
6. An account with `allow_negative = false` never goes below zero. Checked in the service under a row lock (`SELECT ... FOR UPDATE`, ordered by `account_id`).
7. Balances are never stored as a mutable column. They're calculated from postings.

**Balance rule**:
- Debit-normal accounts (`asset`, `expense`): `balance = debits - credits`
- Credit-normal accounts (`liability`, `equity`, `revenue`): `balance = credits - debits`

## Transaction Rules
- Isolation level: `READ COMMITTED` plus explicit row locks. Don't use `SERIALIZABLE` globally.
- One business operation is one transaction, opened in the service layer with `with db.session.begin():`. Routes and tasks never commit.
- Never call an external API (provider, HTTP) while holding a DB transaction or row lock.
- Celery tasks receive IDs, never ORM objects, and re-read state inside their own transaction.

## Build Order (Milestones)
1. **M1 — Skeleton**: `pyproject.toml` (`uv`), app factory, config classes, extensions, `/healthz` and `/readyz`, `structlog` with `request_id`, `problem+json` error handler, Dockerfile, docker-compose (`api`, `postgres`, `redis`), Makefile, `ruff`/`mypy`/`pre-commit`, GitHub Actions.
2. **M2 — Schema**: SQLAlchemy models for every table, first Alembic migration, second migration with raw SQL for triggers/constraints/indexes, integration tests proving each trigger rejects bad data.
3. **M3 — Accounts and posting**: API-key auth with scopes, accounts endpoints, `LedgerService.post_entry` with domain validation and locking, `POST`/`GET /v1/journal-entries`, seed command.
4. **M4 — Idempotency, balances, reversal**: `@idempotent` decorator with `idempotency_records`, balance and statement endpoints, reversal, transfers, trial balance, concurrency test for overdraft protection, `hypothesis` test for trial balance.
5. **M5 — Webhooks and Celery**: Celery wiring, `PaymentProvider` protocol, Paystack adapter, webhook endpoint, processing task with retries, replay endpoint, concurrency test for duplicate webhooks.
6. **M6 — Reconciliation**: Beat container, nightly job, reconciliation tables and endpoints, `respx`-mocked provider tests.
7. **M7 — Stripe adapter**: Proves the abstraction: adding a provider changes no ledger code.
8. **M8 — AWS and polish**: Terraform in `infra/`, OIDC deploy workflow, SQS broker config, README with architecture diagram, design decisions, curl walkthrough, coverage badge.
