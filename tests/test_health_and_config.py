import pytest

from app.config import parse_database_url


def test_healthz_returns_ok(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_parse_database_url():
    settings = parse_database_url("mysql://user:p%40ss@db.example.com:3307/auction")
    assert settings == {
        "host": "db.example.com",
        "port": 3307,
        "user": "user",
        "password": "p@ss",
        "database": "auction",
    }


def test_parse_database_url_default_port():
    assert parse_database_url("mysql://u:p@localhost/auction")["port"] == 3306


@pytest.mark.parametrize(
    "url", ["postgres://u:p@localhost/db", "mysql://u:p@localhost/", "mysql:///db"]
)
def test_parse_database_url_rejects_bad_urls(url):
    with pytest.raises(ValueError):
        parse_database_url(url)
