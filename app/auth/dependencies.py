from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User
from app.core.logging import get_logger
from datetime import datetime

logger = get_logger(__name__)


async def verify_api_key(
    x_api_key: str = Header(..., description="API key for authentication"),
    db: Session = Depends(get_db),
) -> User:
    if not x_api_key.startswith("rag_"):
        logger.warning("invalid_api_key_format", key_prefix=x_api_key[:4])
        raise HTTPException(status_code=401, detail="Invalid API key format")

    api_key_hash = User.hash_api_key(x_api_key)
    user = db.query(User).filter(User.api_key_hash == api_key_hash).first()

    if not user:
        logger.warning("api_key_not_found")
        raise HTTPException(status_code=401, detail="Invalid API key")

    if not user.is_active:
        logger.warning("user_inactive", user_id=user.id)
        raise HTTPException(status_code=403, detail="User account is inactive")

    user.reset_daily_quota()
    db.commit()

    logger.debug("auth_success", user_id=user.id)
    return user


def check_rate_limit(user: User, db: Session):
    now = datetime.utcnow()
    
    if user.last_query_date:
        seconds_since_last = (now - user.last_query_date).total_seconds()
        if seconds_since_last < 60 and user.queries_today >= user.rate_limit_per_min:
            logger.warning("rate_limit_exceeded", user_id=user.id, limit_type="per_minute")
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: {user.rate_limit_per_min} requests per minute",
            )

    user.queries_today += 1
    user.last_query_date = now
    db.commit()
