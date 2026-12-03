import pytest

from app import create_app
from app.config import parse_database_url


def test_healthz_checks_the_database(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert set(body["close_job"]) == {"running", "started_utc", "last_run_utc", "last_closed", "last_error"}


def test_healthz_reports_unreachable_database():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE": {"host": "127.0.0.1", "port": 1, "user": "x",
                     "password": "x", "database": "none_test"},
    })
    response = app.test_client().get("/healthz")
    assert response.status_code == 503
    assert response.get_json()["database"] == "unreachable"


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
