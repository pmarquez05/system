from database import get_user
from passwords import verify_password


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
