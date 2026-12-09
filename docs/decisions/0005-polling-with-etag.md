# 0005: Polling with ETag instead of WebSockets

Status: Accepted (2026-12-08)

## Context

When one friend claims an item, the others should see it within a few seconds. A bill has at most 50 people and changes rarely.

## Options

1. WebSockets or server-sent events for push updates.
2. Polling `GET /bills/{share_token}` every few seconds, with `ETag` and `304 Not Modified` when nothing changed.

## Decision

Option 2. TanStack Query polls the bill, and the server returns `304` with an empty body when the bill's version has not changed.

## Consequences

- Plain HTTP only: no connection state on the server, simple to deploy, and simple to test.
- Updates arrive with a delay of a few seconds, which is fine for this use.
- Unchanged polls are cheap because they return no body.
- WebSockets are left for a later project (Virtual Queue), where real-time updates are the point.
