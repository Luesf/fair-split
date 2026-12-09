from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ExtractionCache(Base):
    """What Claude read from an image, keyed by the image's SHA-256. The image is not kept."""

    __tablename__ = "extraction_cache"

    image_sha256: Mapped[str] = mapped_column(Text, primary_key=True)
    result_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
