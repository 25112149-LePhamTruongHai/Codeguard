import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from codeguard.api import app

c = TestClient(app)


def post(url, **body):
    return c.post(url, json=body)


def test_page():
    assert "CodeGuard" in c.get("/").text


def test_checkdigit():
    assert post("/api/check", scheme="isbn10", code="0306406152").json()["valid"]
    assert post("/api/generate", scheme="iban", code="GBWEST12345698765432").json()["code"] == "GB82WEST12345698765432"
    assert post("/api/generate", scheme="ean13", code="abc").status_code == 400


def test_hamming_and_crc():
    w = post("/api/hamming/encode", value=11).json()["word"]
    assert post("/api/hamming/decode", value=w ^ 4).json() == {"data": 11, "position": 3}
    assert post("/api/hamming/decode", value=w ^ 5).status_code == 400
    assert post("/api/crc32", text="123456789").json()["crc"] == "CBF43926"


def test_rs():
    word = post("/api/rs/encode", text="Xin chào").json()["word"]
    for i in range(5):
        word[i] ^= 255
    assert post("/api/rs/decode", word=word, nsym=10).json()["text"] == "Xin chào"
    assert post("/api/rs/decode", word=[999, 1, 2], nsym=1).status_code == 400
