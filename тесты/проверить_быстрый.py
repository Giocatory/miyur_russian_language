#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Короткие smoke-проверки CLI и действующего AST→C пути миюра.

Полные регрессионные наборы запускаются отдельно командами «тест нативный»,
«тест ир», «тест мир» и «тест мир-владение».
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bootstrap" / "main.py"
EXAMPLE = "примеры/привет.дмю"


def run(*args: str, timeout: int = 45) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args], cwd=ROOT,
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=timeout, check=False,
    )


def require(ok: bool, message: str, details: str = "") -> None:
    if not ok:
        raise AssertionError(message + ("\n" + details if details else ""))
    print("[УСПЕХ] " + message, flush=True)


def main() -> int:
    version = run("версия")
    require(
        version.returncode == 0 and "миюр 0.35.0" in version.stdout,
        "CLI запускается и сообщает версию 0.35.0",
        version.stdout + version.stderr,
    )

    checked = run("проверить", EXAMPLE)
    require(
        checked.returncode == 0 and "проверка прошла" in checked.stdout,
        "семантический анализ принимает базовый файл .дмю",
        checked.stdout + checked.stderr,
    )

    executed = run("запустить", EXAMPLE, timeout=60)
    expected = "Привет, мир!\nЯзык миюр работает.\n"
    require(
        executed.returncode == 0 and executed.stdout == expected,
        "AST→C backend собирает и запускает базовую программу",
        executed.stdout + executed.stderr,
    )

    print("\nSmoke-проверки: 3/3.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] smoke-проверка превысила лимит времени: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except AssertionError as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1)
