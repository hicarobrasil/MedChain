from app.auth.utils import make_password
from app.models.login_record import User


def create_user(session, email="login@test.com", password="password123"):
    user = User(
        username="loginuser",
        email=email,
        password_hash=make_password(password),
        role="patient",
    )
    session.add(user)
    session.commit()
    return user
