import secrets
from hashlib import sha256

from anyio import CapacityLimiter, to_thread
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# OWASP's argon2id minimum. The library default of 64 MiB per hash could exhaust a 512 MB host
# when several people log in at once.
PASSWORD_HASHER = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
# Each hash holds 19 MiB, so a burst of logins has to queue rather than run all at once.
HASHING_SLOTS = CapacityLimiter(2)
UNUSED_HASH = PASSWORD_HASHER.hash(secrets.token_urlsafe())


async def hash_password(password: str) -> str:
    return await to_thread.run_sync(PASSWORD_HASHER.hash, password, limiter=HASHING_SLOTS)


async def password_matches(password: str, password_hash: str | None) -> bool:
    """Do the same work for unknown accounts, so timing doesn't reveal which emails exist."""
    try:
        await to_thread.run_sync(
            PASSWORD_HASHER.verify, password_hash or UNUSED_HASH, password, limiter=HASHING_SLOTS
        )
    except VerifyMismatchError:
        return False
    return password_hash is not None


def new_token() -> str:
    return f"tw_{secrets.token_urlsafe(32)}"


def hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()
