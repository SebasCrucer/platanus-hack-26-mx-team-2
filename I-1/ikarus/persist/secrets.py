"""Credentials at rest (doc §7.7): Fernet symmetric encryption, key from the
server environment (NOT the DB). Plaintext only lives in memory at call time;
ciphertext is what we store; the UI never reads a key back."""
from cryptography.fernet import Fernet

def generate_key() -> str:
    return Fernet.generate_key().decode("utf-8")

class SecretBox:
    def __init__(self, key: str):
        if not key:
            raise ValueError("encryption key is required (set IKARUS_SECRET_KEY)")
        self._f = Fernet(key.encode("utf-8") if isinstance(key, str) else key)

    def encrypt(self, plaintext: str) -> str:
        return self._f.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, token: str) -> str:
        return self._f.decrypt(token.encode("utf-8")).decode("utf-8")
