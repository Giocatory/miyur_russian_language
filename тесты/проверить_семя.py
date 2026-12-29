#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Семя самосборки и встроенный рантайм актуальны, неподвижная точка достигнута.

Тонкая обёртка над инструментами/: встроенный рантайм совпадает со среда/sreda.*;
семя/миюр.c побайтово равно C, который выдаёт собранный из него же компилятор.
"""
import subprocess, sys
from pathlib import Path
К = Path(__file__).resolve().parents[1]
код = 0
for инструмент in ("встроить_среду.py", "обновить_семя.py"):
    r = subprocess.run([sys.executable, str(К / "инструменты" / инструмент), "--проверка"],
                       cwd=К, text=True, encoding="utf-8", errors="replace", capture_output=True)
    print(("[УСПЕХ] " if r.returncode == 0 else "[ПРОВАЛ] ") + инструмент + ": " + (r.stdout + r.stderr).strip().splitlines()[-1])
    код |= r.returncode
sys.exit(1 if код else 0)
