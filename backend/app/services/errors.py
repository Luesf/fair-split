"""Named errors raised by services (ARCHITECTURE.md section 11).

Services know nothing about HTTP; app/core/errors.py maps these to status codes.
"""


class ServiceError(Exception):
    """Base class for expected, user-facing errors."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class BillNotFound(ServiceError):
    pass


class BillExpired(ServiceError):
    pass


class AmountsDoNotAddUp(ServiceError):
    pass


class IdempotencyKeyReused(ServiceError):
    pass
