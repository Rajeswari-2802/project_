"""
Password hashing.

Passwords are never stored. We store a one-way hash made with PBKDF2-SHA256
(Python standard library, no extra package needed):

    stored = "pbkdf2_sha256$<iterations>$<salt>$<hash>"

- salt: 16 random bytes per user, so two users with the same password
  get different hashes.
- iterations: 600,000 rounds make guessing passwords slow for an attacker
  (OWASP recommendation for PBKDF2-SHA256).
"""

import base64
import hashlib
import hmac
import os

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 8


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "$".join([
        ALGORITHM,
        str(ITERATIONS),
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    ])


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_b64, hash_b64 = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
    except (ValueError, TypeError):
        return False
    # compare_digest takes the same time whether the first byte or the last byte differs,
    # so an attacker cannot learn the hash by timing the response.
    return hmac.compare_digest(digest, expected)
