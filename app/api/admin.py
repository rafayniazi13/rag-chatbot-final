from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.user_service import user_service
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


class CreateUserRequest(BaseModel):
    email: EmailStr
    rate_limit_per_min: int = 10


class CreateUserResponse(BaseModel):
    user_id: str
    email: str
    api_key: str
    message: str


@router.post("/users", response_model=CreateUserResponse)
def create_user(
    request: CreateUserRequest,
    db: Session = Depends(get_db),
):
    existing = user_service.get_user_by_email(db, request.email)
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")
    
    user, api_key = user_service.create_user(
        db=db,
        email=request.email,
        rate_limit_per_min=request.rate_limit_per_min,
    )
    
    return CreateUserResponse(
        user_id=user.id,
        email=user.email,
        api_key=api_key,
        message="User created. Save this API key - it won't be shown again.",
    )


@router.post("/users/{user_id}/regenerate-key")
def regenerate_key(
    user_id: str,
    db: Session = Depends(get_db),
):
    try:
        new_api_key = user_service.regenerate_api_key(db, user_id)
        return {
            "api_key": new_api_key,
            "message": "New API key generated. Save it - it won't be shown again.",
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
