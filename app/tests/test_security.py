from app.core.config import get_settings
from app.core.security import create_access_token, decode_token

get_settings.cache_clear()


def test_access_token_roundtrip() -> None:
    settings = get_settings()
    token = create_access_token("42", settings=settings, roles=["user"])
    payload = decode_token(token, settings)
    assert payload["sub"] == "42"
    assert payload["type"] == "access"
    assert payload["roles"] == ["user"]
