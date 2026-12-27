"""R3: kiểm thử đột biến trên một mô-đun lõi. Dùng: python mutate.py [hamming|checkdigit]"""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.BitXor: ast.BitOr, ast.BitOr: ast.BitXor,
        ast.BitAnd: ast.BitOr, ast.LShift: ast.RShift, ast.RShift: ast.LShift, ast.Mod: ast.FloorDiv,
        ast.Mult: ast.Add, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
        ast.Gt: ast.GtE, ast.And: ast.Or, ast.Or: ast.And}


def mutate(source, target):
    """Trả về (mã đã đổi ở điểm thứ target, mô tả) hoặc (None, None)."""
    tree, seen = ast.parse(source), 0
    for node in ast.walk(tree):
        points = []
        if isinstance(node, (ast.BinOp, ast.AugAssign, ast.BoolOp)) and type(node.op) in SWAP:
            points.append(("op", None))
        if isinstance(node, ast.Compare):
            points += [("cmp", i) for i, op in enumerate(node.ops) if type(op) in SWAP]
        if isinstance(node, ast.Constant) and type(node.value) is int:
            points.append(("const", None))
        for kind, i in points:
            if seen == target:
                before = ast.unparse(node)
                if kind == "op":
                    node.op = SWAP[type(node.op)]()
                elif kind == "cmp":
                    node.ops[i] = SWAP[type(node.ops[i])]()
                else:
                    node.value += 1
                return ast.unparse(tree), f"dòng {node.lineno}: `{before}` -> `{ast.unparse(node)}`"
            seen += 1
    return None, None


def main(module):
    root = Path(__file__).resolve().parent
    source = (root / "codeguard" / f"{module}.py").read_text(encoding="utf-8")
    tests = ["tests/test_all.py", "tests/test_properties.py", "tests/test_extra.py"]
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("codeguard", "tests"):
            shutil.copytree(root / name, Path(tmp, name), ignore=shutil.ignore_patterns("__pycache__"))
        target = Path(tmp, "codeguard", f"{module}.py")
        env = dict(os.environ, PYTHONPATH=tmp, PYTHONDONTWRITEBYTECODE="1")
        total, survivors = 0, []
        while True:
            code, label = mutate(source, total)
            if code is None:
                break
            target.write_text(code, encoding="utf-8")
            try:
                failed = subprocess.run(
                    [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider",
                     "-k", "not segno", *tests],
                    cwd=tmp, env=env, capture_output=True, timeout=120).returncode != 0
            except subprocess.TimeoutExpired:
                failed = True
            if not failed:
                survivors.append(label)
            total += 1
            print(f"{total}: {'bị phát hiện' if failed else 'SỐNG SÓT'} - {label}", flush=True)
    killed = total - len(survivors)
    out = [f"# Kiểm thử đột biến: codeguard/{module}.py", "",
           f"Phát hiện {killed}/{total} đột biến ({killed / total:.1%}).", "", "## Đột biến sống sót", ""]
    out += [f"- {s}" for s in survivors] or ["Không có."]
    Path(root, "results").mkdir(exist_ok=True)
    Path(root, "results", f"mutation_{module}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(out[2])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hamming")
