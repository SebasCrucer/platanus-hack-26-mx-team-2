import pytest
from ikarus.persist.secrets import SecretBox, generate_key

def test_encrypt_then_decrypt_roundtrip():
    box = SecretBox(generate_key())
    token = box.encrypt("super-secret-key")
    assert token != "super-secret-key"          # ciphertext, not plaintext
    assert box.decrypt(token) == "super-secret-key"

def test_ciphertext_is_not_reversible_without_key():
    token = SecretBox(generate_key()).encrypt("x")
    with pytest.raises(Exception):
        SecretBox(generate_key()).decrypt(token)  # wrong key fails

def test_missing_key_raises_clear_error():
    with pytest.raises(ValueError, match="encryption key"):
        SecretBox("")
