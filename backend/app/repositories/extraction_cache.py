from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import ExtractionCache


def get(session: Session, image_sha256: str) -> dict[str, Any] | None:
    entry = session.get(ExtractionCache, image_sha256)
    return entry.result_json if entry else None


def put(session: Session, image_sha256: str, result: dict[str, Any]) -> None:
    # Two uploads of the same photo at once both reach here; the second one is a no-op.
    session.execute(
        insert(ExtractionCache)
        .values(image_sha256=image_sha256, result_json=result)
        .on_conflict_do_nothing(index_elements=["image_sha256"])
    )
