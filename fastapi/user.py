from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
import models
import oauth
import schema
import utils


router = APIRouter(prefix="/users", tags=["Users"])
auth_router = APIRouter(tags=["Auth"])


def _role_value(user: models.createuser) -> str:
    role = getattr(user, "role", None)
    return role.value if hasattr(role, "value") else str(role)


def _serialize_user(user: models.createuser) -> schema.UserOut:
    return schema.UserOut.model_validate(
        {
            "id": user.id,
            "name": user.name,
            "phone": user.phone,
            "email": user.email,
            "role": _role_value(user),
            "isactive": user.isactive,
            "isdeleted": user.isdeleted,
            "createdOn": user.createdOn,
        }
    )


def get_current_active_user(current_user: models.createuser = Depends(oauth.get_current_user)):
    if current_user is None or current_user.isdeleted:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user")
    if not current_user.isactive:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    return current_user


def require_admin(current_user: models.createuser = Depends(get_current_active_user)):
    if _role_value(current_user) != schema.RoleEnum.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can perform this action",
        )
    return current_user


def require_roles(*allowed_roles: schema.RoleEnum):
    allowed = {role.value for role in allowed_roles}

    def checker(current_user: models.createuser = Depends(get_current_active_user)):
        if _role_value(current_user) not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return checker


def _get_user_or_404(user_id: int, db: Session) -> models.createuser:
    user = (
        db.query(models.createuser)
        .filter(models.createuser.id == user_id, models.createuser.isdeleted.is_(False))
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def _get_optional_current_user(authorization: str | None, db: Session):
    if not authorization:
        return None

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header")

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid token",
    )
    token_data = oauth.verify_access_token(parts[1], credentials_exception)
    return (
        db.query(models.createuser)
        .filter(models.createuser.id == token_data.id, models.createuser.isdeleted.is_(False))
        .first()
    )


@auth_router.post("/login", response_model=schema.UserLoginResponse)
def login(user_credentials: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = (
        db.query(models.createuser)
        .filter(models.createuser.email == user_credentials.username, models.createuser.isdeleted.is_(False))
        .first()
    )
    if user is None or not utils.verify(user_credentials.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.isactive:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    token = oauth.create_access_token({"id": str(user.id)})
    return schema.UserLoginResponse(access_token=token, user=_serialize_user(user))


@router.post("/", response_model=schema.UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    user: schema.UserCreate,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    existing_user = (
        db.query(models.createuser)
        .filter(models.createuser.email == user.email, models.createuser.isdeleted.is_(False))
        .first()
    )
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")

    total_users = db.query(models.createuser.id).filter(models.createuser.isdeleted.is_(False)).count()
    current_user = _get_optional_current_user(authorization, db)

    if total_users == 0:
        if user.role != schema.RoleEnum.admin:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="First user must be admin",
            )
    else:
        if current_user is None or current_user.isdeleted or not current_user.isactive:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
        if _role_value(current_user) != schema.RoleEnum.admin.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can create users")

    db_user = models.createuser(
        name=user.name,
        phone=user.phone,
        email=user.email,
        password=utils.hash(user.password),
        role=models.UserRole(user.role.value),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return _serialize_user(db_user)


@router.get("/", response_model=list[schema.UserOut])
def get_all_users(
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_admin),
):
    users = (
        db.query(models.createuser)
        .filter(models.createuser.isdeleted.is_(False))
        .order_by(models.createuser.id.asc())
        .all()
    )
    return [_serialize_user(user) for user in users]


@router.get("/{user_id}", response_model=schema.UserOut)
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_admin),
):
    user = _get_user_or_404(user_id, db)
    return _serialize_user(user)


@router.put("/{user_id}", response_model=schema.UserOut)
def update_user(
    user_id: int,
    payload: schema.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_admin),
):
    user = _get_user_or_404(user_id, db)
    updates = payload.model_dump(exclude_unset=True)

    if "email" in updates and updates["email"] != user.email:
        existing_user = (
            db.query(models.createuser)
            .filter(
                models.createuser.email == updates["email"],
                models.createuser.id != user_id,
                models.createuser.isdeleted.is_(False),
            )
            .first()
        )
        if existing_user:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    if "name" in updates:
        user.name = updates["name"]
    if "phone" in updates:
        user.phone = updates["phone"]
    if "email" in updates:
        user.email = updates["email"]
    if "password" in updates:
        user.password = utils.hash(updates["password"])
    if "role" in updates:
        user.role = models.UserRole(updates["role"].value)
    if "isactive" in updates:
        user.isactive = updates["isactive"]

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_admin),
):
    user = _get_user_or_404(user_id, db)
    user.isdeleted = True
    user.isactive = False
    db.commit()
    return None
