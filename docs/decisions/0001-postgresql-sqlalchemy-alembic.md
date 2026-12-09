# 0001: PostgreSQL from day one, with SQLAlchemy 2.0 and Alembic

Status: Accepted (2026-12-08)

## Context

Bills, items, participants and claims are relational data with foreign keys, uniqueness rules (one name per bill, case-insensitive) and cascading deletes. Production will use managed PostgreSQL.

## Options

1. SQLite locally, PostgreSQL in production.
2. PostgreSQL everywhere, run in Docker locally.
3. A document store.

## Decision

Option 2. PostgreSQL 18 in Docker Compose locally, SQLAlchemy 2.0 for queries, and Alembic for every schema change.

## Consequences

- Local, CI and production behave the same (Twelve-Factor: dev/prod parity). No surprises from SQLite's looser typing or missing features such as `JSONB`.
- Developers need Docker running to run integration tests.
- Every schema change goes through an Alembic migration, which gives a reviewable history of the schema.
