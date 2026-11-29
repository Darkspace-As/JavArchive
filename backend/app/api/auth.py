from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.security import audit, auth
from app.security.policy import policy

router = APIRouter(prefix="/auth")


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=512)


class Identity(BaseModel):
    username: str


@router.post("/login", response_model=Identity)
def login(body: Login, request: Request, response: Response, db: auth.DB):
    try:
        username = auth.authenticate(body.username, body.password)
    except HTTPException as exc:
        if exc.status_code == 401:
            audit.record(db, 'login_failed')
            db.commit()
        raise
    audit.record(db, 'login_success')
    token = auth.issue_session(db, request.cookies.get(auth.COOKIE))
    response.set_cookie(auth.COOKIE, token, max_age=auth.TTL, httponly=True,
                        samesite="strict", secure=policy.secure_cookie, path="/api/v1")
    return {"username": username}


@router.get("/me", response_model=Identity)
def me(username: Annotated[str, Depends(auth.require_admin)]):
    return {"username": username}


@router.post("/logout", status_code=204)
def logout(request: Request, db: auth.DB):
    token = request.cookies.get(auth.COOKIE)
    if token and len(token) <= 128:
        auth.revoke_session(db, token, log_logout=True)
    response = Response(status_code=204)
    response.delete_cookie(auth.COOKIE, path="/api/v1", httponly=True, samesite="strict",
                           secure=policy.secure_cookie)
    return response
