import secrets
from hashlib import sha256

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# OWASP's argon2id minimum. The library default of 64 MiB per hash could exhaust a 512 MB host
# when several people log in at once.
PASSWORD_HASHER = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
UNUSED_HASH = PASSWORD_HASHER.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    return PASSWORD_HASHER.hash(password)


def password_matches(password: str, password_hash: str | None) -> bool:
    """Do the same work for unknown accounts, so timing doesn't reveal which emails exist."""
    try:
        PASSWORD_HASHER.verify(password_hash or UNUSED_HASH, password)
    except VerifyMismatchError:
        return False
    return password_hash is not None


def new_token() -> str:
    return f"tw_{secrets.token_urlsafe(32)}"


def hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()
