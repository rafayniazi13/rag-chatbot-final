import uuid
from sqlalchemy.orm import Session
from app.db.models import User
from app.core.logging import get_logger

logger = get_logger(__name__)


class UserService:
    @staticmethod
    def create_user(db: Session, email: str, rate_limit_per_min: int = 10) -> tuple[User, str]:
        user_id = str(uuid.uuid4())
        api_key = User.generate_api_key()
        api_key_hash = User.hash_api_key(api_key)

        user = User(
            id=user_id,
            email=email,
            api_key_hash=api_key_hash,
            rate_limit_per_min=rate_limit_per_min,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        logger.info("user_created", user_id=user_id, email=email)
        return user, api_key

    @staticmethod
    def get_user_by_email(db: Session, email: str) -> User:
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def deactivate_user(db: Session, user_id: str):
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_active = False
            db.commit()
            logger.info("user_deactivated", user_id=user_id)

    @staticmethod
    def regenerate_api_key(db: Session, user_id: str) -> str:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")

        new_api_key = User.generate_api_key()
        user.api_key_hash = User.hash_api_key(new_api_key)
        db.commit()

        logger.info("api_key_regenerated", user_id=user_id)
        return new_api_key


user_service = UserService()
