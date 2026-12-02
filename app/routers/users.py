import hashlib
import secrets
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.database import get_session
from app.models import User

router = APIRouter(prefix="/users", tags=["users"])
auth_router = APIRouter(prefix="/auth", tags=["auth"])


def hash_password(password: str) -> str:
    """Transforme un mot de passe en empreinte SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


class UserCreateRequest(BaseModel):
    username: str
    password: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class PasswordUpdate(BaseModel):
    new_password: str


@router.post("/", status_code=201, summary="Créer un compte utilisateur")
def create_user(data: UserCreateRequest, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.username == data.username)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Nom d'utilisateur déjà utilisé")

    raw_password = data.password or secrets.token_urlsafe(8)
    user = User(username=data.username, password=hash_password(raw_password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return {
        "id": user.id,
        "username": user.username,
        "generated_password": None if data.password else raw_password,
    }


@auth_router.post("/login", summary="Connexion utilisateur")
def login(data: LoginRequest, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == data.username)).first()
    if not user or user.password != hash_password(data.password):
        raise HTTPException(status_code=401, detail="Identifiants invalides")
    if user.is_blocked:
        raise HTTPException(status_code=403, detail="Compte bloqué")

    return {
        "user_id": user.id,
        "username": user.username,
        "is_admin": user.is_admin,
    }


@router.patch("/{uid}/password", summary="Modifier le mot de passe")
def update_password(uid: int, data: PasswordUpdate, session: Session = Depends(get_session)):
    user = session.get(User, uid)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    user.password = hash_password(data.new_password)
    session.add(user)
    session.commit()
    return {"message": "Mot de passe mis à jour"}


@router.patch("/{uid}/block", summary="Bloquer un compte utilisateur")
def block_user(uid: int, session: Session = Depends(get_session)):
    user = session.get(User, uid)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    user.is_blocked = True
    session.add(user)
    session.commit()
    return {"id": user.id, "username": user.username, "is_blocked": user.is_blocked}