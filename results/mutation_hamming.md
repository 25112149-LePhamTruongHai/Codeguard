# Kiểm thử đột biến: codeguard/hamming.py

Phát hiện 57/62 đột biến (91.9%).

## Đột biến sống sót

- dòng 7: `0` -> `1`
- dòng 19: `word |= (data >> i & 1) << pos - 1` -> `word ^= (data >> i & 1) << pos - 1`
- dòng 25: `word |= (word.bit_count() & 1) << 7` -> `word ^= (word.bit_count() & 1) << 7`
- dòng 23: `word |= 1 << p - 1` -> `word ^= 1 << p - 1`
- dòng 29: `int | None` -> `int ^ None`
