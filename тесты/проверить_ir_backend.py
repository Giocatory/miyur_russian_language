#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Быстрые дифференциальные проверки экспериментального IR→C backend."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bootstrap" / "main.py"
EXAMPLE = "примеры/ир_основа.дмю"


def run(*args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def require(condition: bool, message: str, details: str = "") -> None:
    if not condition:
        raise AssertionError(message + ("\n" + details if details else ""))
    print("[УСПЕХ] " + message, flush=True)


def main() -> int:
    ast = run("запустить", EXAMPLE, "--backend", "ast")
    ir = run("запустить", EXAMPLE, "--backend", "ir")
    require(
        ast.returncode == 0 and ir.returncode == 0 and ast.stdout == ir.stdout,
        "AST и IR backend совпадают по коду возврата и стандартному выводу",
        f"AST:\n{ast.stdout}{ast.stderr}\nIR:\n{ir.stdout}{ir.stderr}",
    )

    c_path = ROOT / "тесты" / "_временный_ir_backend.c"
    try:
        translated = run("перевести", EXAMPLE, "--backend", "ir", "-о", str(c_path))
        c_text = c_path.read_text(encoding="utf-8") if c_path.exists() else ""
        require(
            translated.returncode == 0 and "goto bb_" in c_text and "miyur_fn_" in c_text,
            "команда перевести генерирует C из базовых блоков IR",
            translated.stdout + translated.stderr,
        )
        russian_flag = run("запустить", EXAMPLE, "--движок", "ир")
        require(
            russian_flag.returncode == 0 and russian_flag.stdout == ir.stdout,
            "русский параметр --движок ир выбирает тот же IR-backend",
            russian_flag.stdout + russian_flag.stderr,
        )
    finally:
        c_path.unlink(missing_ok=True)

    # Проверяем границы int64, строковые сравнения и вещественные сравнения
    # отдельно от основного примера, чтобы регрессии числового lowering
    # не скрывались за обычными арифметическими значениями.
    source = """функция главная() -> цел:
    пусть минимум = -9223372036854775807 - 1
    пусть максимум = 9223372036854775807
    печать(минимум)
    печать(максимум)
    печать(\"а\" < \"б\")
    печать(3.5 > 2.0)
    вернуть 0
"""
    with tempfile.TemporaryDirectory(prefix="миюр_ir_границы_") as tmp:
        boundary_file = Path(tmp) / "границы.дмю"
        boundary_file.write_text(source, encoding="utf-8")
        boundary_ast = run("запустить", str(boundary_file), "--backend", "ast")
        boundary_ir = run("запустить", str(boundary_file), "--backend", "ir")
        require(
            boundary_ast.returncode == 0
            and boundary_ir.returncode == 0
            and boundary_ast.stdout == boundary_ir.stdout,
            "AST и IR совпадают на границах int64 и сравнениях",
            f"AST:\n{boundary_ast.stdout}{boundary_ast.stderr}\nIR:\n{boundary_ir.stdout}{boundary_ir.stderr}",
        )

    unsupported = run("собрать", "примеры/поток_управления.дмю", "--backend", "ir")
    require(
        unsupported.returncode != 0
        and "встроенная функция «диапазон» пока не поддерживается" in unsupported.stderr,
        "неподдерживаемый цикл для отклоняется диагностикой IR-backend",
        unsupported.stdout + unsupported.stderr,
    )
    print("\nIR-backend: 5 проверок, 0 ошибок.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, subprocess.TimeoutExpired) as exc:
        print("[ОШИБКА] " + str(exc), file=sys.stderr)
        raise SystemExit(1)
