
from pwdlib import PasswordHash

# Configure Argon2 password hashing
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Convert a plain-text password into a secure hash."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def verify_and_update_password(
    plain_password: str,
    hashed_password: str
) -> tuple[bool, str | None]:
    """Verify a password and generate an updated hash if necessary."""
    return password_hash.verify_and_update(
        plain_password,
        hashed_password
    )
