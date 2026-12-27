"""Phần nóng của CRC được biên dịch bằng Numba (cài thêm: pip install "codeguard[fast]").

Cho cùng kết quả với CRC.table và CRC.slicing8, hỗ trợ bậc tối đa 64.
"""
from functools import lru_cache

import numpy as np
from numba import njit

from .crc import CRC, _reflect


@njit(cache=True)
def _table_refl(d, t, reg):
    for i in range(d.size):
        reg = t[0, (reg ^ d[i]) & 255] ^ (reg >> 8)
    return reg


@njit(cache=True)
def _slice_refl(d, t, reg):
    end = d.size - d.size % 8
    for i in range(0, end, 8):
        v = np.uint64(0)
        for j in range(8):
            v |= np.uint64(d[i + j]) << np.uint64(8 * j)
        v ^= reg
        reg = (t[7, v & 255] ^ t[6, (v >> 8) & 255] ^ t[5, (v >> 16) & 255]
               ^ t[4, (v >> 24) & 255] ^ t[3, (v >> 32) & 255] ^ t[2, (v >> 40) & 255]
               ^ t[1, (v >> 48) & 255] ^ t[0, v >> 56])
    for i in range(end, d.size):
        reg = t[0, (reg ^ d[i]) & 255] ^ (reg >> 8)
    return reg


@njit(cache=True)
def _table_norm(d, t, reg):
    for i in range(d.size):
        reg = (reg << 8) ^ t[0, (reg >> 56) ^ d[i]]
    return reg


@njit(cache=True)
def _slice_norm(d, t, reg):
    end = d.size - d.size % 8
    for i in range(0, end, 8):
        v = np.uint64(0)
        for j in range(8):
            v = (v << 8) | np.uint64(d[i + j])
        v ^= reg
        reg = (t[7, v >> 56] ^ t[6, (v >> 48) & 255] ^ t[5, (v >> 40) & 255]
               ^ t[4, (v >> 32) & 255] ^ t[3, (v >> 24) & 255] ^ t[2, (v >> 16) & 255]
               ^ t[1, (v >> 8) & 255] ^ t[0, v & 255])
    for i in range(end, d.size):
        reg = (reg << 8) ^ t[0, (reg >> 56) ^ d[i]]
    return reg


@lru_cache(maxsize=256)
def _tables(model: CRC) -> np.ndarray:
    if not model.refin:
        return np.array(model._slices, dtype=np.uint64)
    poly = _reflect(model.poly, model.width)
    t0 = []
    for b in range(256):
        r = b
        for _ in range(8):
            r = (r >> 1) ^ (poly if r & 1 else 0)
        t0.append(r)
    tables = [t0]
    for _ in range(7):
        tables.append([(r >> 8) ^ t0[r & 255] for r in tables[-1]])
    return np.array(tables, dtype=np.uint64)


def _run(model: CRC, data: bytes, refl, norm) -> int:
    if model.width > 64:
        raise ValueError("chỉ hỗ trợ bậc <= 64")
    d = np.frombuffer(data, dtype=np.uint8)
    t = _tables(model)
    if model.refin:
        reg = int(refl(d, t, np.uint64(_reflect(model.init, model.width))))
        return model._final(_reflect(reg, model.width))
    shift = 64 - model.width
    return model._final(int(norm(d, t, np.uint64(model.init << shift))) >> shift)


def table(model: CRC, data: bytes) -> int:
    return _run(model, data, _table_refl, _table_norm)


def slicing8(model: CRC, data: bytes) -> int:
    return _run(model, data, _slice_refl, _slice_norm)
