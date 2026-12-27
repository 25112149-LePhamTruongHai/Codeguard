"""F5: API web. Tài liệu API tự sinh tại /docs."""
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import checkdigit as cd, hamming, rs
from .crc import CRC32

app = FastAPI(title="CodeGuard", version="1.0.0")
Scheme = Literal["isbn10", "isbn13", "ean13", "luhn", "iban", "verhoeff", "issn"]


class Code(BaseModel):
    scheme: Scheme
    code: str = Field(max_length=200)


class HammingIn(BaseModel):
    value: int = Field(ge=0, le=255)
    extended: bool = True


class Text(BaseModel):
    text: str = Field(max_length=200)


class RSIn(BaseModel):
    word: list[int] = Field(max_length=255)
    nsym: int = Field(ge=1, le=254)
    erasures: list[int] = Field(default=[], max_length=255)


def bad(e: Exception):
    raise HTTPException(400, str(e))


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/api/check")
def check(x: Code):
    return {"valid": getattr(cd, f"{x.scheme}_valid")(x.code)}


@app.post("/api/generate")
def generate(x: Code):
    """code là phần thân chưa có chữ số kiểm tra. IBAN: mã nước + BBAN."""
    try:
        s = x.code.replace(" ", "").replace("-", "").upper()
        if x.scheme == "iban":
            return {"code": s[:2] + cd.iban_check(s[:2], s[2:]) + s[2:]}
        return {"code": s + getattr(cd, f"{x.scheme}_check")(s)}
    except ValueError as e:
        bad(e)


@app.post("/api/hamming/encode")
def h_encode(x: HammingIn):
    try:
        return {"word": hamming.encode(x.value, x.extended)}
    except ValueError as e:
        bad(e)


@app.post("/api/hamming/decode")
def h_decode(x: HammingIn):
    try:
        data, position = hamming.decode(x.value, x.extended)
        return {"data": data, "position": position}
    except ValueError as e:
        bad(e)


@app.post("/api/crc32")
def crc32(x: Text):
    return {"crc": f"{CRC32.table(x.text.encode()):08X}"}


@app.post("/api/rs/encode")
def rs_encode(x: Text, nsym: int = 10):
    try:
        return {"word": list(rs.encode(x.text.encode(), nsym)), "nsym": nsym}
    except ValueError as e:
        bad(e)


@app.post("/api/rs/decode")
def rs_decode(x: RSIn):
    try:
        data = rs.decode(bytes(x.word), x.nsym, x.erasures)
        return {"text": data.decode(errors="replace")}
    except ValueError as e:
        bad(e)
