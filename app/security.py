"""Password hashing shared by auth and registration."""

from passlib.context import CryptContext

# pbkdf2_sha256 avoids native bcrypt quirks on newer Python (e.g. 3.13) while staying secure for coursework.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
