from sqlalchemy.orm import Session

from app.repositories import health as health_repo


def database_is_up(session: Session) -> bool:
    return health_repo.database_responds(session)
