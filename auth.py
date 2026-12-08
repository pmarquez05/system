from database import create_user, get_user
from passwords import verify_password


def create_account(
    username: str,
    full_name: str,
    password: str,
    db_path: str | None = None,
) -> dict:
    if db_path is None:
        return create_user(username, full_name, password)
    return create_user(username, full_name, password, db_path)


def authenticate(
    username: str, password: str, db_path: str | None = None
) -> dict | None:
    user = (
        get_user(username.strip())
        if db_path is None
        else get_user(username.strip(), db_path)
    )
    if user is None or not verify_password(password, user["password_hash"]):
        return None
    return {
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
    }
