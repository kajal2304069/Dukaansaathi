"""Shop sign-up / login. Passwords are PBKDF2-hashed; sessions are signed JWTs (30 days)."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .config import BASE_DIR
from .db import SessionLocal, get_db
from .models import Shop
from .seed import seed

router = APIRouter(prefix="/api/auth", tags=["auth"])
TOKEN_DAYS = 30


def _secret() -> str:
    key = os.getenv("SECRET_KEY", "").strip()
    if key:
        return key
    f = BASE_DIR / ".secret_key"  # generated once, so logins survive a restart
    if f.exists():
        return f.read_text().strip()
    key = secrets.token_hex(32)
    try:
        f.write_text(key)
    except OSError:
        pass
    return key


SECRET = _secret()


def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()
    return f"pbkdf2${salt}${h}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex(), h)


def make_token(shop_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS)
    return jwt.encode({"sub": str(shop_id), "exp": exp}, SECRET, algorithm="HS256")


def shop_out(s: Shop) -> dict:
    return {"id": s.id, "name": s.name, "owner_name": s.owner_name, "login_id": s.login_id}


def norm_login(v: str) -> str:
    return re.sub(r"\s+", "", (v or "").strip().lower())


def create_shop(db: Session, name: str, owner: Optional[str], login_id: str, password: str, sample_data: bool = False) -> Shop:
    shop = Shop(name=name.strip(), owner_name=(owner or "").strip() or None, login_id=norm_login(login_id), password_hash=hash_password(password))
    db.add(shop)
    db.commit()
    if sample_data:
        db.info["shop_id"] = shop.id
        try:
            seed(db)
        finally:
            db.info.pop("shop_id", None)
    return shop


# ---- a tiny brute-force brake: 8 wrong passwords per login id per 10 minutes
_FAILS: dict = {}


def _check_rate(login_id: str):
    now = time.time()
    hits = [t for t in _FAILS.get(login_id, []) if now - t < 600]
    _FAILS[login_id] = hits
    if len(hits) >= 8:
        raise HTTPException(429, "Bahut zyada galat koshish. 10 minute baad dobara try karein.")


class SignupIn(BaseModel):
    shop_name: str
    owner_name: Optional[str] = None
    login_id: str
    password: str
    sample_data: bool = False


class LoginIn(BaseModel):
    login_id: str
    password: str


@router.post("/signup")
def signup(body: SignupIn, db: Session = Depends(get_db)):
    if len(body.shop_name.strip()) < 2:
        raise HTTPException(400, "Dukaan ka naam likhiye")
    lid = norm_login(body.login_id)
    if len(lid) < 3:
        raise HTTPException(400, "Mobile number ya username kam se kam 3 akshar ka hona chahiye")
    if len(body.password) < 6:
        raise HTTPException(400, "Password kam se kam 6 akshar ka rakhiye")
    if db.query(Shop).filter(Shop.login_id == lid).first():
        raise HTTPException(409, "Ye mobile number / username pehle se registered hai. Login kijiye.")
    shop = create_shop(db, body.shop_name, body.owner_name, lid, body.password, body.sample_data)
    return {"token": make_token(shop.id), "shop": shop_out(shop)}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    lid = norm_login(body.login_id)
    _check_rate(lid)
    shop = db.query(Shop).filter(Shop.login_id == lid).first()
    if not shop or not verify_password(body.password, shop.password_hash):
        _FAILS.setdefault(lid, []).append(time.time())
        raise HTTPException(401, "Mobile number / username ya password galat hai")
    _FAILS.pop(lid, None)
    return {"token": make_token(shop.id), "shop": shop_out(shop)}


def _shop_id_from(authorization: Optional[str]) -> int:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Login zaroori hai")
    try:
        data = jwt.decode(authorization.split(" ", 1)[1], SECRET, algorithms=["HS256"])
        return int(data["sub"])
    except Exception:
        raise HTTPException(401, "Session khatam ho gaya. Dobara login kijiye.")


def get_shop_db(authorization: Optional[str] = Header(None)):
    """Dependency for every shop route: checks the login token and returns a session locked to that shop."""
    sid = _shop_id_from(authorization)
    db = SessionLocal()
    try:
        if not db.get(Shop, sid):
            raise HTTPException(401, "Ye dukaan ab maujood nahi hai. Dobara login kijiye.")
        db.info["shop_id"] = sid
        yield db
    finally:
        db.close()


@router.get("/me")
def me(db: Session = Depends(get_shop_db)):
    return shop_out(db.get(Shop, db.info["shop_id"]))
