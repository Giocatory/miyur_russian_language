#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Импорт модулей: Python-bootstrap и нативный front-end обязаны вести себя одинаково.

тесты/согласованность_модули/<ок__|ош__>кейс/главный.дмю
 * ок__*: оба принимают, C побайтово совпадает, программа запускается и печатает одно и то же;
 * ош__*: оба отвергают; ожидание.txt — «точно» (строка ошибки совпадает дословно)
   или «позиция» (совпадает префикс файл:строка:).
"""
import subprocess, sys, tempfile
from pathlib import Path
К = Path(__file__).resolve().parents[1]
def run(c, **kw): return subprocess.run(c, cwd=К, text=True, encoding="utf-8", errors="replace", capture_output=True, **kw)
def строка_ошибки(r):
    for л in (r.stdout + r.stderr).splitlines():
        if л.startswith("ошибка: "): return л[len("ошибка: "):]
    return ""
with tempfile.TemporaryDirectory() as t:
    нат = Path(t) / "нат"
    r = run([sys.executable, "bootstrap/main.py", "собрать", "компилятор/миюр.дмю", "-о", str(нат)])
    if r.returncode: print("сборка нативного не удалась", r.stdout, r.stderr); sys.exit(1)
    ошибок = всего = 0
    for д in sorted((К / "тесты" / "согласованность_модули").iterdir()):
        if not д.is_dir(): continue
        всего += 1
        гл = str(д.relative_to(К) / "главный.дмю")
        py, nv = run([sys.executable, "bootstrap/main.py", "проверить", гл]), run([str(нат), "проверить", гл])
        if д.name.startswith("ок__"):
            if py.returncode or nv.returncode:
                ошибок += 1; print(f"[ПРОВАЛ] {д.name}: ждали принять, py={py.returncode} нат={nv.returncode}", строка_ошибки(py), строка_ошибки(nv)); continue
            a, b = Path(t) / "a.c", Path(t) / "b.c"
            run([sys.executable, "bootstrap/main.py", "перевести", гл, "-о", str(a)]); run([str(нат), "перевести", гл, "-о", str(b)])
            if a.read_bytes() != b.read_bytes():
                ошибок += 1; print(f"[ПРОВАЛ] {д.name}: C различается"); continue
            o1 = run([sys.executable, "bootstrap/main.py", "запустить", гл]).stdout
            o2 = run([str(нат), "запустить", гл], env={**__import__("os").environ, "МИЮР_СРЕДА": str(К / "среда")}).stdout
            if o1 != o2 or not o1:
                ошибок += 1; print(f"[ПРОВАЛ] {д.name}: вывод различается: {o1!r} / {o2!r}")
        else:
            режим, ожидаемое = (д / "ожидание.txt").read_text(encoding="utf-8").splitlines()[:2]
            if not py.returncode or not nv.returncode:
                ошибок += 1; print(f"[ПРОВАЛ] {д.name}: ждали отказ, py={py.returncode} нат={nv.returncode}"); continue
            a, b = строка_ошибки(py), строка_ошибки(nv)
            хорошо = (a == b == ожидаемое) if режим == "точно" else (a.startswith(ожидаемое) and b.startswith(ожидаемое))
            if not хорошо:
                ошибок += 1; print(f"[ПРОВАЛ] {д.name}:\n   ждали ({режим}): {ожидаемое}\n   py : {a}\n   нат: {b}")
    print(f"Модули, согласованность front-end: {всего - ошибок}/{всего}")
    sys.exit(1 if ошибок else 0)
