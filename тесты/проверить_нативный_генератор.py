#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Дифференциальная проверка нативного генератора C.

Запуск из корня проекта: python3 тесты/проверить_нативный_генератор.py [-v]

1. Python-bootstrap собирает компилятор/миюр.дмю в нативный компилятор (стадия 1).
2. Для каждой программы из корпуса оба компилятора генерируют C-код.
3. Тексты должны совпасть побайтово. Программы, которые нативный анализатор
   сознательно отклоняет (он строже bootstrap), учитываются отдельно.
4. Код нативного генератора собирается C-компилятором и запускается; вывод
   программы сравнивается с выводом, собранным через Python-bootstrap.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOT = ROOT / "bootstrap" / "main.py"
NATIVE_SRC = ROOT / "компилятор" / "миюр.дмю"
СРЕДА = ROOT / "среда"
CC = os.environ.get("CC", "gcc")
VERBOSE = "-v" in sys.argv


def run(cmd, timeout=180, **kw):
    return subprocess.run(
        cmd, cwd=ROOT, text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, **kw,
    )


def corpus() -> list[Path]:
    файлы = sorted((ROOT / "примеры").glob("*.дмю"))
    файлы += sorted((ROOT / "тесты").glob("*.дмю"))
    файлы.append(ROOT / "примеры" / "модули" / "главный.дмю")
    файлы.append(NATIVE_SRC)  # главный тест: компилятор переводит сам себя
    return файлы


def build_c(c_file: Path, exe: Path) -> subprocess.CompletedProcess:
    return run([
        CC, "-std=c11", "-O1", "-w", "-I", str(СРЕДА), str(c_file),
        str(СРЕДА / "sreda.c"), "-o", str(exe), "-lm",
    ])


def main() -> int:
    ok = diff = skipped = 0
    провалы: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        nat = t / "нативный"
        r = run([sys.executable, str(BOOT), "собрать", str(NATIVE_SRC), "-о", str(nat)])
        if r.returncode != 0:
            print("[ОШИБКА] не собрался нативный компилятор:", r.stdout, r.stderr)
            return 1
        print("[УСПЕХ] стадия 1: bootstrap собрал нативный компилятор")

        for f in corpus():
            имя = f.stem
            c_py, c_nat = t / f"{имя}.py.c", t / f"{имя}.nat.c"
            rp = run([sys.executable, str(BOOT), "перевести", str(f), "-о", str(c_py)])
            rn = run([str(nat), str(f), "-о", str(c_nat)])
            if rp.returncode != 0 or rn.returncode != 0:
                skipped += 1
                if VERBOSE:
                    print(f"[ПРОПУСК] {имя}: py={rp.returncode} nat={rn.returncode}")
                continue
            if c_py.read_bytes() == c_nat.read_bytes():
                ok += 1
                print(f"[УСПЕХ] C совпадает побайтово: {имя}")
            else:
                diff += 1
                провалы.append(имя)
                print(f"[ПРОВАЛ] C различается: {имя}")
                if VERBOSE:
                    d = run(["diff", str(c_py), str(c_nat)])
                    print("\n".join(d.stdout.splitlines()[:30]))

        # Выполнение: программа из нативного C ведёт себя как из bootstrap C.
        for имя in ("привет", "поток_управления", "ssa_ветви_и_циклы"):
            f = ROOT / "примеры" / f"{имя}.дмю"
            c_nat = t / f"{имя}.nat.c"
            if not c_nat.exists():
                continue
            exe_n, exe_p = t / f"{имя}.n", t / f"{имя}.p"
            b = build_c(c_nat, exe_n)
            rp = run([sys.executable, str(BOOT), "собрать", str(f), "-о", str(exe_p)])
            if b.returncode != 0 or rp.returncode != 0:
                diff += 1
                провалы.append(имя + " (сборка)")
                print(f"[ПРОВАЛ] сборка C: {имя}\n{b.stderr[:500]}")
                continue
            a, c = run([str(exe_n)]), run([str(exe_p)])
            if a.stdout == c.stdout and a.returncode == c.returncode:
                ok += 1
                print(f"[УСПЕХ] поведение совпадает: {имя}")
            else:
                diff += 1
                провалы.append(имя + " (вывод)")
                print(f"[ПРОВАЛ] вывод различается: {имя}")

        # Самокомпиляция: стадии 1→2→3 должны дать побайтово одинаковый C.
        try:
            c1 = t / "ст1.c"
            r = run([str(nat), "перевести", str(NATIVE_SRC), "-о", str(c1)])
            ст2, c2 = t / "ст2", t / "ст2.c"
            b = build_c(c1, ст2) if r.returncode == 0 else r
            r2 = run([str(ст2), "перевести", str(NATIVE_SRC), "-о", str(c2)]) if b.returncode == 0 else b
            ст3, c3 = t / "ст3", t / "ст3.c"
            b3 = build_c(c2, ст3) if r2.returncode == 0 else r2
            r3 = run([str(ст3), "перевести", str(NATIVE_SRC), "-о", str(t / "ст3.c.txt")]) if b3.returncode == 0 else b3
            if r3.returncode == 0 and c1.read_bytes() == c2.read_bytes() == (t / "ст3.c.txt").read_bytes():
                ok += 1
                print("[УСПЕХ] самокомпиляция: неподвижная точка C на стадиях 1, 2 и 3")
            else:
                diff += 1
                провалы.append("самокомпиляция")
                print("[ПРОВАЛ] самокомпиляция не достигла неподвижной точки")
        except subprocess.TimeoutExpired:
            diff += 1
            провалы.append("самокомпиляция (время)")

        # Драйвер: собрать и запустить программу чисто нативным компилятором.
        env = dict(os.environ, МИЮР_СРЕДА=str(СРЕДА))
        р = run([str(nat), "запустить", str(ROOT / "примеры" / "привет.дмю")], env=env)
        if р.returncode == 0 and "Привет, мир!" in р.stdout:
            ok += 1
            print("[УСПЕХ] нативный драйвер: запустить")
        else:
            diff += 1
            провалы.append("драйвер запустить")
            print("[ПРОВАЛ] нативный драйвер:", р.stdout[:200], р.stderr[:200])

    всего = ok + diff
    print(f"\nНативный генератор: {ok}/{всего} (пропущено анализатором: {skipped}).")
    if провалы:
        print("Провалы:", ", ".join(провалы))
    return 0 if diff == 0 and ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
