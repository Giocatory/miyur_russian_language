#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Бенчмарки миюр против C (без проверок и с проверками переполнения) и Rust.

python3 бенчмарки/запустить.py [повторов=5]
Rust измеряется, только если найден rustc. Берётся минимум из N запусков;
вывод всех вариантов обязан совпадать, иначе замер недействителен.
"""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

Б = Path(__file__).resolve().parent
КОРЕНЬ = Б.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
CC = os.environ.get("CC", "gcc")
ПРОГРАММЫ = ["фиб", "сумма", "решето", "структуры", "строки"]


def sh(cmd, **kw):
    return subprocess.run(cmd, text=True, encoding="utf-8", stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, **kw)


def замер(exe):
    лучшее, вывод = None, None
    for _ in range(N):
        t = time.perf_counter()
        r = sh([str(exe)])
        d = time.perf_counter() - t
        if r.returncode != 0:
            return None, f"код {r.returncode}"
        вывод = r.stdout
        лучшее = d if лучшее is None else min(лучшее, d)
    return лучшее, вывод


def main():
    t = Path(tempfile.mkdtemp())
    rustc = shutil.which("rustc")
    таблица, ошибки = [], 0
    for п in ПРОГРАММЫ:
        варианты = {}
        exe = t / (п + ".miyur")
        r = sh([sys.executable, str(КОРЕНЬ / "bootstrap" / "main.py"), "собрать", str(Б / f"{п}.дмю"), "-о", str(exe)])
        if r.returncode == 0:
            варианты["миюр (gcc -O2)"] = exe
        else:
            print("сборка миюр не удалась:", п, r.stdout, r.stderr); ошибки += 1
        for суф, имя in (("", "C без проверок"), ("_checked", "C с проверками")):
            c = Б / f"{п}{суф}.c"
            if c.exists():
                e = t / (п + суф + ".c.bin")
                if sh([CC, "-std=c11", "-O2", str(c), "-o", str(e)]).returncode == 0:
                    варианты[имя] = e
        if rustc and (Б / f"{п}.rs").exists():
            e = t / (п + ".rs.bin")
            if sh([rustc, "-O", str(Б / f"{п}.rs"), "-o", str(e)]).returncode == 0:
                варианты["Rust -O"] = e
        рез, эталон = {}, None
        for имя, e in варианты.items():
            д, вывод = замер(e)
            if д is None:
                print(f"[ПРОВАЛ] {п}/{имя}: {вывод}"); ошибки += 1; continue
            if эталон is None:
                эталон = вывод
            if вывод != эталон:
                print(f"[ПРОВАЛ] {п}/{имя}: вывод отличается"); ошибки += 1; continue
            рез[имя] = д
        таблица.append((п, рез))
    print(f"\nМинимум из {N} запусков, секунды (Rust {'есть' if rustc else 'не найден — не измерялся'}):\n")
    base = "C без проверок"
    for п, рез in таблица:
        print(f"{п}:")
        b = рез.get(base)
        for имя, д in рез.items():
            отн = f"  ×{д / b:.2f} к C" if b else ""
            print(f"  {имя:<18} {д:8.3f}{отн}")
    return 1 if ошибки else 0


sys.exit(main())
