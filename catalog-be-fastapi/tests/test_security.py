from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_and_verify():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_jwt_roundtrip():
    token = create_access_token(subject=42, role="admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["peran"] == "admin"
    assert payload["type"] == "access"
