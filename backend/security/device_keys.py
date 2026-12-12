"""
Device keys for ESP32 sensor nodes.

A device cannot type a password, so each one gets a long random key
(256 bits) when an admin registers it. The ESP32 sends it in every request:

    X-Device-Key: <key>

Only the SHA-256 hash is stored. Because the key is long and random
(not chosen by a person), a plain SHA-256 is enough; slow hashing like
PBKDF2 is only needed for human passwords that can be guessed.
"""

import hashlib
import hmac
import secrets


def new_device_key() -> str:
    return secrets.token_urlsafe(32)


def hash_device_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def device_key_matches(key: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_device_key(key), stored_hash)
