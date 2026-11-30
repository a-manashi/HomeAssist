"""Alembic database URL escaping tests."""

from __future__ import annotations

from app.core.config import build_database_url


def test_build_database_url_encodes_special_password_characters() -> None:
    url = build_database_url(
        user="u%ser",
        password="p@ss:w/ord%42",
        host="127.0.0.1",
        port=3307,
        database="homeassist_db",
    )
    assert "u%25ser" in url
    assert "p%40ss%3Aw%2Ford%2542" in url
    assert "@127.0.0.1:3307/homeassist_db?charset=utf8mb4" in url


def test_alembic_configparser_escape_preserves_percent_encoding() -> None:
    """ConfigParser interpolation requires doubling '%' before set_main_option."""
    raw = build_database_url(
        user="homeassist",
        password="a%b@c:d/e",
        host="mysql",
        port=3306,
        database="homeassist_db",
    )
    escaped = raw.replace("%", "%%")
    # After ConfigParser interpolation, '%%' becomes '%'.
    restored = escaped.replace("%%", "%")
    assert restored == raw
    assert "%25" in raw  # password '%' is percent-encoded
    assert "%%25" in escaped
