from fastapi import APIRouter, Depends

from app.models.user import User
from app.schemas.auth import UserResponse
from app.security.dependencies import get_current_user, require_role


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user

@router.get("/admin")
def admin_dashboard(
    current_user: User = Depends(require_role("admin"))
):
    return {
        "message": "Welcome to the Admin Dashboard",
        "username": current_user.username,
        "role": current_user.role
    }