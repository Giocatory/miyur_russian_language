#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Защита от алгоритмических регрессий компилятора.

Front-end нативного компилятора на собственном исходнике (~6000 строк) работал ~1,3 с из-за
квадратичных мест (копирование всех переменных программы в каждом снимке, пересоздание таблиц
по всему дереву для каждой функции). После исправления — ~0,09 с. Порог 1,0 с (лучший из трёх
запусков) оставляет 10-кратный запас на медленные машины, но ловит возврат квадратичности.
"""
import subprocess, sys, tempfile, time
from pathlib import Path
К = Path(__file__).resolve().parents[1]
ПОРОГ = 1.0
with tempfile.TemporaryDirectory() as t:
    нат = Path(t) / "нат"
    r = subprocess.run([sys.executable, "bootstrap/main.py", "собрать", "компилятор/миюр.дмю", "-о", str(нат)],
                       cwd=К, text=True, encoding="utf-8", errors="replace", capture_output=True)
    if r.returncode: print("сборка нативного не удалась", r.stderr[:300]); sys.exit(1)
    лучшее = 1e9
    for _ in range(3):
        c = time.perf_counter()
        r = subprocess.run([str(нат), "проверить", "компилятор/миюр.дмю"], cwd=К, capture_output=True)
        лучшее = min(лучшее, time.perf_counter() - c)
        if r.returncode: print("проверка собственного исходника не прошла"); sys.exit(1)
    хорошо = лучшее < ПОРОГ
    print(("[УСПЕХ] " if хорошо else "[ПРОВАЛ] ") + f"front-end на собственном исходнике: {лучшее:.3f} с (порог {ПОРОГ} с)")
    sys.exit(0 if хорошо else 1)
