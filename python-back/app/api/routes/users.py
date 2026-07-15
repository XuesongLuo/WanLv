from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user, require_admin, require_self, require_self_or_admin, require_super_admin
from app.core.response import success_response
from app.db.session import get_db
from app.domain.user.schemas import (
    AdminCreateRequest,
    AdminLoginRequest,
    AdminUserUpdateRequest,
    NormalUserLoginRequest,
    NormalUserRegisterRequest,
    NormalUserUpdateRequest,
    PhoneCodeLoginRequest,
    PhoneCodeSendRequest,
    RealNameVerifyRequest,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/user")


@router.get("/init")
async def init_super_admin(db: Session = Depends(get_db)):
    return success_response(UserService(db).init_super_admin())


@router.post("/admin/login")
async def admin_login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    return success_response(UserService(db).admin_login(payload).model_dump())


@router.post("/admin/add")
async def create_admin(
    payload: AdminCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_super_admin),
):
    return success_response(UserService(db).create_admin(payload, current_user).model_dump())


@router.post("/normal/register")
async def normal_register(payload: NormalUserRegisterRequest, db: Session = Depends(get_db)):
    return success_response(UserService(db).register_normal_user(payload).model_dump())


@router.post("/normal/login")
async def normal_login(payload: NormalUserLoginRequest, db: Session = Depends(get_db)):
    return success_response(UserService(db).normal_login(payload).model_dump())


@router.post("/normal/code/send")
async def send_normal_user_phone_code(payload: PhoneCodeSendRequest, db: Session = Depends(get_db)):
    return success_response(UserService(db).send_normal_user_phone_code(payload).model_dump())


@router.post("/normal/code/login")
async def normal_phone_code_login(payload: PhoneCodeLoginRequest, db: Session = Depends(get_db)):
    return success_response(UserService(db).normal_phone_code_login(payload).model_dump())


@router.post("/normal/real-name/verify")
async def verify_normal_user_real_name(
    payload: RealNameVerifyRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self(payload.userId, current_user)
    return success_response(UserService(db).verify_normal_user_real_name(payload).model_dump())


@router.put("/admin/update")
async def update_admin_user(
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(UserService(db).update_admin_user(payload).model_dump())


@router.put("/normal/update")
async def update_normal_user(
    payload: NormalUserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self_or_admin(payload.id, current_user)
    return success_response(UserService(db).update_normal_user(payload).model_dump())


@router.get("/admin/page")
async def page_admin_users(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(UserService(db).page_admin_users(pageNum, pageSize).model_dump())


@router.get("/normal/page")
async def page_normal_users(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(UserService(db).page_normal_users(pageNum, pageSize).model_dump())


@router.get("/admin/{user_id}")
async def get_admin_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(UserService(db).get_admin_user_by_id(user_id).model_dump())


@router.delete("/admin/{user_id}")
async def delete_admin_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_super_admin),
):
    UserService(db).delete_admin_user(user_id)
    return success_response()


@router.get("/normal/{user_id}")
async def get_normal_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self_or_admin(user_id, current_user)
    return success_response(UserService(db).get_normal_user_by_id(user_id).model_dump())


@router.delete("/normal/{user_id}")
async def delete_normal_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    UserService(db).delete_normal_user(user_id)
    return success_response()
