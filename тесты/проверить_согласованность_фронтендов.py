#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Оба front-end (Python-bootstrap и нативный) обязаны одинаково принимать и
отвергать программы из тесты/согласованность/ (ок__* принимаются, ош__* — нет),
а для принятых — выдавать побайтово одинаковый C."""
import subprocess, sys, tempfile
from pathlib import Path
К = Path(__file__).resolve().parents[1]
def run(c): return subprocess.run(c, cwd=К, text=True, encoding="utf-8", errors="replace", capture_output=True)
with tempfile.TemporaryDirectory() as t:
    нат = Path(t) / "нат"
    r = run([sys.executable, "bootstrap/main.py", "собрать", "компилятор/миюр.дмю", "-о", str(нат)])
    if r.returncode: print("сборка нативного не удалась", r.stdout, r.stderr); sys.exit(1)
    ошибок = 0; всего = 0
    for f in sorted((К / "тесты" / "согласованность").glob("*.дмю")):
        ждём_принять = f.name.startswith("ок__")
        py = run([sys.executable, "bootstrap/main.py", "проверить", str(f)])
        nv = run([str(нат), "проверить", str(f)])
        py_ок, nv_ок = py.returncode == 0, nv.returncode == 0
        всего += 1
        if py_ок != ждём_принять or nv_ок != ждём_принять:
            ошибок += 1
            print(f"[ПРОВАЛ] {f.name}: ждали {'принять' if ждём_принять else 'отвергнуть'}, python={'принял' if py_ок else 'отверг'}, нативный={'принял' if nv_ок else 'отверг'}")
            print("   нативный:", (nv.stdout + nv.stderr).strip()[:200]); continue
        if ждём_принять:
            a, b = Path(t) / "a.c", Path(t) / "b.c"
            run([sys.executable, "bootstrap/main.py", "перевести", str(f), "-о", str(a)])
            run([str(нат), "перевести", str(f), "-о", str(b)])
            if a.read_bytes() != b.read_bytes():
                ошибок += 1; print(f"[ПРОВАЛ] {f.name}: C различается")
    print(f"Согласованность front-end: {всего - ошибок}/{всего}")
    sys.exit(1 if ошибок else 0)
