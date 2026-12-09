from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_session

# Injected with Depends so tests can swap in a session bound to a test transaction.
SessionDep = Annotated[Session, Depends(get_session)]

# auto_error=False: a missing token is not an error here. Each service decides whether the
# action needs one, and answers 401 or 403 in the Problem Details format.
_bearer = HTTPBearer(auto_error=False)


def _bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str | None:
    return credentials.credentials if credentials else None


# The admin or participant token from "Authorization: Bearer <token>", if any.
TokenDep = Annotated[str | None, Depends(_bearer_token)]
