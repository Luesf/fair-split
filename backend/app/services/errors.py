"""Named errors raised by services (ARCHITECTURE.md section 11).

Services know nothing about HTTP; app/core/errors.py maps these to status codes.
"""


class ServiceError(Exception):
    """Base class for expected, user-facing errors."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


# Not found and gone
class BillNotFound(ServiceError):
    pass


class BillExpired(ServiceError):
    pass


class ItemNotFound(ServiceError):
    pass


class ParticipantNotFound(ServiceError):
    pass


# Authorization (ARCHITECTURE.md section 9)
class NotAuthenticated(ServiceError):
    """No token, or a token that belongs to nobody on this bill."""


class NotAllowed(ServiceError):
    """A valid token that does not permit this action."""


# Conflicts
class BillLocked(ServiceError):
    pass


class NameTaken(ServiceError):
    pass


class NameAlreadyPicked(ServiceError):
    pass


class IdempotencyKeyReused(ServiceError):
    pass


class VersionConflict(ServiceError):
    """The edit was based on an older version: someone else changed the bill first."""


# Rules about the content
class AmountsDoNotAddUp(ServiceError):
    pass


class TooManyParticipants(ServiceError):
    pass


class PaymentsDoNotAddUp(ServiceError):
    pass


class InvalidEdit(ServiceError):
    """An edit that refers to items or people that are not on the bill."""
