"""Participants and claims (ARCHITECTURE.md sections 9 and 10)."""

from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

# Names up to 40 characters (ARCHITECTURE.md section 14).
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class ParticipantCreate(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    display_name: DisplayName


class ParticipantUpdate(BaseModel):
    """Rename, release the name so it can be picked again, or both."""

    model_config = ConfigDict(strict=True, extra="forbid")

    display_name: DisplayName | None = None
    release: bool = False

    @model_validator(mode="after")
    def change_something(self) -> Self:
        if self.display_name is None and not self.release:
            raise ValueError("Give a new display_name, or release: true.")
        return self


class ParticipantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    display_name: str
    position: int
    # Whether someone has picked this name. The token itself is never returned here.
    is_picked: bool
    paid_cents: int


class ClaimOut(BaseModel):
    item_id: UUID
    participant_id: UUID


class ParticipantSelected(BaseModel):
    # Shown once; only its hash is stored. The browser keeps it in localStorage.
    participant_token: str
    participant: ParticipantOut
