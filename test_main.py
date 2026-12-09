import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_convert_get_valid():
    response = client.get("/convert?num=42")
    assert response.status_code == 200
    assert response.json() == {
        "decimal": 42,
        "binary": "101010",
        "octal": "52",
        "hex": "2A",
    }


def test_convert_post_valid():
    response = client.post("/convert", json={"num": 42})
    assert response.status_code == 200
    assert response.json() == {
        "decimal": 42,
        "binary": "101010",
        "octal": "52",
        "hex": "2A",
    }


def test_convert_zero():
    expected = {
        "decimal": 0,
        "binary": "0",
        "octal": "0",
        "hex": "0",
    }
    get_resp = client.get("/convert?num=0")
    assert get_resp.status_code == 200
    assert get_resp.json() == expected

    post_resp = client.post("/convert", json={"num": 0})
    assert post_resp.status_code == 200
    assert post_resp.json() == expected


def test_convert_uppercase_hex_without_prefixes():
    response = client.get("/convert?num=2748")
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "decimal": 2748,
        "binary": "101010111100",
        "octal": "5274",
        "hex": "ABC",
    }
    assert not data["binary"].startswith("0b")
    assert not data["octal"].startswith("0o")
    assert not data["hex"].startswith("0x")


@pytest.mark.parametrize(
    "query",
    [
        "",
        "?num=",
        "?num=-5",
        "?num=3.14",
        "?num=42.0",
        "?num=abc",
        "?num=!@#",
        "?num=+42",
        "?num=42a",
    ],
)
def test_convert_get_invalid_api_returns_404_json(query):
    response = client.get(f"/convert{query}", headers={"Accept": "application/json"})
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


@pytest.mark.parametrize(
    "payload",
    [
        {"num": -1},
        {"num": 3.14},
        {"num": 42.0},
        {"num": "42"},
        {"num": "abc"},
        {"num": "@#$"},
        {"num": True},
        {"num": None},
        {},
    ],
)
def test_convert_post_invalid_api_returns_404_json(payload):
    response = client.post(
        "/convert",
        json=payload,
        headers={"Accept": "application/json"},
    )
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


def test_convert_post_malformed_json_returns_404_json():
    response = client.post(
        "/convert",
        content="{invalid json",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


def test_unknown_route_api_returns_404_json():
    response = client.get("/unknown-route", headers={"Accept": "application/json"})
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


@pytest.mark.parametrize(
    "path",
    [
        "/convert?num=abc",
        "/convert?num=-10",
        "/convert?num=3.5",
        "/convert",
        "/nonexistent-page",
    ],
)
def test_browser_invalid_get_redirects_and_renders_404_html(path):
    headers = {"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}

    no_follow = client.get(path, headers=headers, follow_redirects=False)
    assert no_follow.status_code == 303
    assert no_follow.headers["location"] == "/404"

    followed = client.get(path, headers=headers, follow_redirects=True)
    assert followed.status_code == 404
    assert followed.url.path == "/404"
    assert "text/html" in followed.headers["content-type"]
    assert "404 - Not Found" in followed.text
    assert "Invalid input or page does not exist" in followed.text


def test_browser_invalid_post_redirects_to_404_html():
    headers = {"Accept": "text/html"}
    response = client.post("/convert", json={"num": -5}, headers=headers, follow_redirects=True)
    assert response.status_code == 404
    assert response.url.path == "/404"
    assert "text/html" in response.headers["content-type"]
    assert "404 - Not Found" in response.text
