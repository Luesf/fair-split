"""Bill states. Open bills accept claims; locked bills do not."""

from enum import StrEnum


class BillStatus(StrEnum):
    OPEN = "open"
    LOCKED = "locked"
