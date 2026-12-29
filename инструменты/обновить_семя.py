#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Обновляет семя самосборки: семя/миюр.c — единый C-файл компилятора вместе с рантаймом.

Цепочка (Python нужен ТОЛЬКО разработчику компилятора, пользователю семени достаточно C-компилятора):
  стадия 0: Python-bootstrap собирает компилятор/миюр.дмю          -> компилятор №1
  стадия 1: №1 переводит исходник в единый C (--целиком)            -> кандидат в семя
  стадия 2: C-компилятор собирает семя -> компилятор №2; №2 снова переводит исходник
  проверка: результат стадии 2 побайтово равен семени (неподвижная точка).

  python3 инструменты/обновить_семя.py            # пересобрать и записать семя
  python3 инструменты/обновить_семя.py --проверка # только проверить, что семя актуально (код 1, если нет)
"""
import os, subprocess, sys, tempfile
from pathlib import Path

К = Path(__file__).resolve().parents[1]
СЕМЯ = К / "семя" / "миюр.c"
CC = os.environ.get("CC", "gcc")


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=К, text=True, encoding="utf-8", errors="replace",
                          capture_output=True, **kw)


def main() -> int:
    только_проверка = "--проверка" in sys.argv
    r = run([sys.executable, "инструменты/встроить_среду.py", "--проверка"])
    if r.returncode:
        print(r.stdout.strip()); return 1
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        r = run([sys.executable, "bootstrap/main.py", "собрать", "компилятор/миюр.дмю", "-о", str(t / "н1")])
        if r.returncode: print("стадия 0 не удалась:", r.stdout, r.stderr); return 1
        r = run([str(t / "н1"), "перевести", "компилятор/миюр.дмю", "--целиком", "-о", str(t / "кандидат.c")])
        if r.returncode: print("стадия 1 не удалась:", r.stdout, r.stderr); return 1
        r = run([CC, "-std=c11", "-O1", "-w", str(t / "кандидат.c"), "-o", str(t / "н2"), "-lm"])
        if r.returncode: print("сборка кандидата не удалась:", r.stderr[:500]); return 1
        r = run([str(t / "н2"), "перевести", "компилятор/миюр.дмю", "--целиком", "-о", str(t / "стадия2.c")])
        if r.returncode: print("стадия 2 не удалась:", r.stdout, r.stderr); return 1
        кандидат, стадия2 = (t / "кандидат.c").read_bytes(), (t / "стадия2.c").read_bytes()
        if кандидат != стадия2:
            print("НЕТ неподвижной точки: C стадий 1 и 2 различается"); return 1
        if только_проверка:
            if not СЕМЯ.exists() or СЕМЯ.read_bytes() != кандидат:
                print("семя/миюр.c устарело: запустите python3 инструменты/обновить_семя.py"); return 1
            print("семя актуально, неподвижная точка достигнута"); return 0
        СЕМЯ.parent.mkdir(exist_ok=True)
        СЕМЯ.write_bytes(кандидат)
        print(f"семя обновлено: {СЕМЯ.relative_to(К)} ({len(кандидат)} байт), неподвижная точка достигнута")
    return 0


sys.exit(main())
