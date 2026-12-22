"""Local workspace identities and server-side permissions."""
import base64
import hashlib
import io
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager, closing
from app.optimization import action_db
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from PIL import Image, ImageOps
from pydantic import BaseModel, Field, HttpUrl, ConfigDict

from app.billing import project_names, workspace

router = APIRouter()
COOKIE = "cloudpulse_multi_session"


@contextmanager
def database():
    path = Path(os.environ.get("CLOUDPULSE_DB", workspace() / ".accounts.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY, password TEXT, role TEXT NOT NULL,
                scope TEXT, profile TEXT NOT NULL DEFAULT '{}')""")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                digest TEXT PRIMARY KEY, username TEXT, expires INTEGER)""")
            if not db.execute("SELECT 1 FROM users WHERE username='owner'").fetchone():
                db.execute("INSERT OR IGNORE INTO users(username,role) VALUES ('owner','owner')")
            yield db
    finally:
        db.close()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600000)
    return salt + "." + derived.hex()


def verify(password, stored):
    return secrets.compare_digest(password_hash(password, stored.split(".")[0]), stored)


def start_session(db, response, username):
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires <= ?", (time.time(),))
    db.execute("INSERT INTO sessions VALUES (?,?,?)", (digest(token), username, time.time()+28800))
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=28800)


def public(row):
    return dict(username=row["username"], role=row["role"], projects=json.loads(row["scope"] or "[]"),
                profile=json.loads(row["profile"]), protected=bool(row["password"]))


def current(request: Request):
    with database() as db:
        row = db.execute("SELECT * FROM users WHERE username='owner' AND password IS NULL").fetchone()
        if row is None:
            row = db.execute("""SELECT u.* FROM sessions s JOIN users u USING(username)
                              WHERE digest=? AND expires>?""",
                             (digest(request.cookies.get(COOKIE, "")), time.time())).fetchone()
        if row is None:
            raise HTTPException(401, "Sign in to CloudPulse.")
        return public(row)


def owner(user=Depends(current)):
    if user["role"] != "owner":
        raise HTTPException(403, "Workspace owner required.")
    return user


class Login(BaseModel):
    username: str = Field(pattern=r"^[a-z0-9][a-z0-9_.-]{0,39}$")
    password: str = Field(min_length=12, max_length=128)


class Password(BaseModel):
    previous: str = Field(default="", max_length=128)
    password: str = Field(min_length=12, max_length=128)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(default="", max_length=80)
    email: str = Field(default="", max_length=180)
    job: str = Field(default="", max_length=80)
    company: str = Field(default="", max_length=100)
    team: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=100)
    bio: str = Field(default="", max_length=400)
    photo: str = Field(default="", max_length=3000000)
    links: dict[str, HttpUrl] = Field(default_factory=dict, max_length=15)


class Grant(BaseModel):
    role: Literal["viewer", "analyst"]
    projects: list[str] = Field(default_factory=list, max_length=200)


class Member(Login, Grant):
    pass


@router.get("/me")
def me(user=Depends(current)):
    return user


@router.post("/login")
def login(data: Login, response: Response):
    with database() as db:
        row = db.execute("SELECT * FROM users WHERE username=?", (data.username,)).fetchone()
        if not row or not row["password"] or not verify(data.password, row["password"]):
            raise HTTPException(401, "Incorrect username or password.")
        start_session(db, response, data.username)
        return public(row)


@router.post("/logout")
def logout(request: Request, response: Response):
    with database() as db:
        db.execute("DELETE FROM sessions WHERE digest=?", (digest(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.post("/password")
def password(data: Password, response: Response, user=Depends(current)):
    name = user["username"]
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT password FROM users WHERE username=?", (name,)).fetchone()
        if not row or (row["password"] and not verify(data.previous, row["password"])):
            raise HTTPException(403, "Current password is incorrect.")
        db.execute("UPDATE users SET password=? WHERE username=?", (password_hash(data.password), name))
        db.execute("DELETE FROM sessions WHERE username=?", (name,))
        start_session(db, response, name)
    return {"ok": True}


def thumbnail(value):
    try:
        raw = base64.b64decode(value.split(",", 1)[1], validate=True)
        with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG", "WEBP"]) as img:
            if img.width * img.height > 16000000:
                raise ValueError
            img.thumbnail((320, 320))
            result = io.BytesIO()
            ImageOps.exif_transpose(img).convert("RGB").save(result, "JPEG", quality=88)
            return "data:image/jpeg;base64," + base64.b64encode(result.getvalue()).decode()
    except (ValueError, IndexError, OSError, Image.DecompressionBombError):
        raise HTTPException(422, "Choose a valid JPEG, PNG or WebP up to 16 megapixels.")


@router.post("/me")
def save_profile(profile: Profile, user=Depends(current)):
    if profile.photo and profile.photo != user["profile"].get("photo"):
        profile.photo = thumbnail(profile.photo)
    with database() as db:
        db.execute("UPDATE users SET profile=? WHERE username=?", (profile.model_dump_json(), user["username"]))
    return profile


def catalog():
    return project_names()


def scope(data):
    if not data.projects or not set(data.projects).issubset(catalog()):
        raise HTTPException(422, "Select at least one available project.")
    return json.dumps(sorted(set(data.projects)))


@router.get("/members")
def members(user=Depends(owner)):
    with database() as db:
        rows = db.execute("SELECT username,role,scope FROM users WHERE role!='owner' ORDER BY username")
        return {"catalog": catalog(), "members": [dict(username=r[0], role=r[1], projects=json.loads(r[2])) for r in rows]}


@router.post("/members")
def create_member(data: Member, user=Depends(owner)):
    if not user["protected"]:
        raise HTTPException(409, "Set the owner password first.")
    with database() as db:
        try:
            db.execute("INSERT INTO users(username,password,role,scope) VALUES (?,?,?,?)",
                       (data.username, password_hash(data.password), data.role, scope(data)))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Username already exists.")
    return {"ok": True}


@router.post("/members/{username}")
def update_member(username: str, data: Grant, user=Depends(owner)):
    with database() as db:
        if not db.execute("UPDATE users SET role=?,scope=? WHERE username=? AND role!='owner'",
                          (data.role, scope(data), username)).rowcount:
            raise HTTPException(404, "Unknown member.")
    return {"ok": True}


@router.post("/members/{username}/revoke")
def revoke(username: str, user=Depends(owner)):
    with database() as db:
        if not db.execute("DELETE FROM users WHERE username=? AND role!='owner'", (username,)).rowcount:
            raise HTTPException(404, "Unknown member.")
        db.execute("DELETE FROM sessions WHERE username=?", (username,))
        with closing(action_db()) as actions, actions:
            actions.execute("DELETE FROM actions WHERE username=?", (username,))
    return {"ok": True}
