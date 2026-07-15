from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user, require_admin, require_self_or_admin
from app.core.response import success_response
from app.db.session import get_db
from app.services.profile_service import ProfileService

router = APIRouter()


@router.get("/agent/digital-profile/{user_id}")
async def get_user_digital_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self_or_admin(user_id, current_user)
    return success_response(ProfileService(db).get_by_user_id(user_id).model_dump())


@router.get("/user/admin/digital-profile")
async def list_user_digital_profiles(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ProfileService(db).list_profiles(pageNum, pageSize).model_dump())

