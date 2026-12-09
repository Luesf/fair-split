from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db import get_session

# Injected with Depends so tests can swap in a session bound to a test transaction.
SessionDep = Annotated[Session, Depends(get_session)]
