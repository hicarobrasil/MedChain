"""API descartável para o Collection Runner do Postman."""
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.conftest import app
from app.database import Base, get_db

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Base.metadata.create_all(engine)
mailbox = {}
revoked = set()


def session():
    with Session(engine) as db:
        yield db


def receive(email, username, token):
    mailbox[email] = token


@app.get("/test/mail/{email}")
def verification(email: str):
    return {"token": mailbox.pop(email, None)}


app.dependency_overrides[get_db] = session
patch("app.auth.dependencies.get_session", session).start()
patch("app.auth.routes.send_verification_email", receive).start()
patch("app.auth.dependencies.redis_client.is_token_blacklisted", revoked.__contains__).start()
patch("app.auth.routes.redis_client.add_token_to_blacklist",
      lambda jti, ttl: revoked.add(jti)).start()
