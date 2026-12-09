from typing import Any

from sqlalchemy.orm import Session

from app.models import IdempotencyKey


def get(session: Session, key: str) -> IdempotencyKey | None:
    return session.get(IdempotencyKey, key)


def add(session: Session, key: str, request_hash: str, response_json: dict[str, Any]) -> None:
    session.add(IdempotencyKey(key=key, request_hash=request_hash, response_json=response_json))


def delete(session: Session, record: IdempotencyKey) -> None:
    session.delete(record)
