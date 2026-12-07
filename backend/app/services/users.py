"""HR user administration rules (SPEC §2, §3)."""

from sqlalchemy import exists, func, select, update
from sqlalchemy.orm import Session

from app.domain.enums import RequestStatus, Role
from app.errors import conflict, not_found, unprocessable
from app.models import AdvanceRequest, LeaveRequest, User
from app.schemas import UserCreate, UserUpdate
from app.security import hash_password


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Kullanıcı bulunamadı.")
    return user


def _validate_manager(db: Session, user_id: int | None, manager_id: int) -> User:
    manager = db.get(User, manager_id)
    if manager is None or not manager.is_active:
        raise unprocessable("invalid_manager", "Yönetici bulunamadı veya pasif.")
    if manager.role not in (Role.MANAGER, Role.HR):
        raise unprocessable(
            "invalid_manager", "Yönetici olarak sadece Yönetici veya İK atanabilir."
        )
    # Walk up the chain from the new manager: reaching the user would create a cycle.
    seen: set[int] = set()
    current: User | None = manager
    while current is not None:
        if current.id == user_id:
            raise unprocessable("manager_cycle", "Bu atama yönetici zincirinde döngü oluşturur.")
        if current.id in seen:  # defensive: pre-existing bad data
            break
        seen.add(current.id)
        current = current.manager
    return manager


def _email_taken(db: Session, email: str, exclude_id: int | None = None) -> bool:
    cond = func.lower(User.email) == email.lower()
    if exclude_id is not None:
        cond = cond & (User.id != exclude_id)
    return bool(db.scalar(select(exists().where(cond))))


def create_user(db: Session, body: UserCreate) -> User:
    if _email_taken(db, body.email):
        raise conflict("email_taken", "Bu e-posta adresi zaten kayıtlı.")
    if body.manager_id is not None:
        _validate_manager(db, None, body.manager_id)
    user = User(
        email=body.email.lower(),
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        role=body.role,
        manager_id=body.manager_id,
        hire_date=body.hire_date,
    )
    db.add(user)
    db.flush()
    return user


def _move_manager_step_to_hr(db: Session, user_id: int) -> None:
    """A user without a manager has no manager step: hand waiting requests to HR (SPEC §4)."""
    for model in (LeaveRequest, AdvanceRequest):
        db.execute(
            update(model)
            .where(model.user_id == user_id, model.status == RequestStatus.PENDING_MANAGER)
            .values(status=RequestStatus.PENDING_HR)
        )


def update_user(db: Session, user: User, body: UserUpdate) -> User:
    fields = body.model_fields_set

    if "manager_id" in fields and body.manager_id != user.manager_id:
        if body.manager_id is None:
            _move_manager_step_to_hr(db, user.id)
        else:
            _validate_manager(db, user.id, body.manager_id)
        user.manager_id = body.manager_id

    reactivating = "is_active" in fields and body.is_active is True and not user.is_active
    if (
        reactivating and user.manager_id is not None
    ):  # (a manager set in this PATCH is already applied)
        # While the user was inactive their manager may have been deactivated or demoted
        # (allowed then: no *active* reports). Re-check, or requests would go to a dead end.
        _validate_manager(db, user.id, user.manager_id)

    deactivating = "is_active" in fields and body.is_active is False and user.is_active
    demoting = "role" in fields and body.role == Role.EMPLOYEE and user.role != Role.EMPLOYEE
    leaving_hr = (
        user.role == Role.HR
        and user.is_active
        and (deactivating or ("role" in fields and body.role not in (None, Role.HR)))
    )
    if leaving_hr:
        other_active_hr = db.scalar(
            select(
                exists().where(User.role == Role.HR, User.is_active.is_(True), User.id != user.id)
            )
        )
        if not other_active_hr:
            raise conflict(
                "last_active_hr",
                "Sistemde en az bir aktif İK kullanıcısı kalmalı; aksi halde İK onayı bekleyen "
                "talepler sonuçlanamaz.",
            )

    if deactivating or demoting:
        has_active_reports = db.scalar(
            select(exists().where(User.manager_id == user.id, User.is_active.is_(True)))
        )
        if has_active_reports:
            raise conflict(
                "has_active_reports",
                "Bu kullanıcıya bağlı aktif çalışanlar var; önce yöneticilerini değiştirin.",
            )

    for name in ("full_name", "role", "hire_date", "is_active"):
        if name in fields:
            value = getattr(body, name)
            if value is None:
                raise unprocessable("invalid_value", f"'{name}' boş bırakılamaz.")
            setattr(user, name, value)
    if "password" in fields and body.password:
        user.password_hash = hash_password(body.password)

    db.flush()
    db.refresh(user)
    return user
