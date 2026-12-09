"""Bearer tokens (ARCHITECTURE.md section 9): 128 random bits, stored only as hashes."""

import hashlib
import hmac
import secrets


def new_token() -> str:
    # 16 random bytes = 128 bits, URL-safe so it can go in a link.
    return secrets.token_urlsafe(16)


def hash_token(token: str) -> str:
    # A fast hash is enough: the tokens are random, so there is nothing to brute-force
    # the way there would be with a human-chosen password.
    return hashlib.sha256(token.encode()).hexdigest()


def token_matches(token: str, token_hash: str) -> bool:
    # Constant-time comparison, so response timing does not reveal the hash.
    return hmac.compare_digest(hash_token(token), token_hash)
