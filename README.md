# CodeGuard
    py -m venv .venv
    .venv\Scripts\python -m pip install -e ".[web,dev]"
    .venv\Scripts\python -m pytest
    .venv\Scripts\python -m uvicorn codeguard.api:app --reload
    .venv\Scripts\python -m pdoc codeguard -o docs
    start docs\index.html
Mở http://127.0.0.1:8000

# Thực nghiệm N1–N3
    .venv\Scripts\python -m pip install reedsolo segno crccheck crcmod
    .venv\Scripts\python experiments.py all

