#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собирает релизные артефакты компилятора миюр из семени (семя/миюр.c) — Python здесь
нужен только как «клей»: сами бинарники получаются C-компилятором из единого C-файла.

  python3 сборка/собрать_релиз.py [каталог_результата]    (по умолчанию ./dist)

Артефакты (имя содержит версию):
  miyur-<v>-linux-x86_64.tar.gz     статический бинарник: Ubuntu, Fedora и любой Linux x86-64
  miyur-<v>-windows-x86_64.zip      miyur.exe (кросс-сборка mingw-w64, зависит только от kernel32/msvcrt)
  miyur_<v>_amd64.deb               пакет Ubuntu/Debian        (нужен dpkg-deb)
  miyur-<v>-1.x86_64.rpm            пакет Fedora/RHEL/openSUSE (нужен rpmbuild)
  SHA256SUMS

Нет нужного инструмента (mingw, dpkg-deb, rpmbuild) — соответствующий артефакт пропускается с пояснением.
Для запуска собранной программы пользователю по-прежнему нужен C-компилятор (gcc/clang): миюр переводит
программу в C и вызывает его.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

К = Path(__file__).resolve().parents[1]
СЕМЯ = К / "семя" / "миюр.c"


def версия() -> str:
    m = re.search(r'ВЕРСИЯ = "([^"]+)"', (К / "bootstrap" / "main.py").read_text(encoding="utf-8"))
    return m.group(1)


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", capture_output=True, **kw)


def найти(*имена):
    for и in имена:
        п = shutil.which(и)
        if п:
            return п
    return None


def документы(куда: Path):
    куда.mkdir(parents=True, exist_ok=True)
    for ф in ("README.md", "CHANGELOG.md"):
        shutil.copy2(К / ф, куда / ф)
    shutil.copy2(К / "сборка" / "УСТАНОВКА.md", куда / "УСТАНОВКА.md")
    shutil.copy2(К / "docs" / "СПЕЦИФИКАЦИЯ_ТЕКУЩЕГО_ЯЗЫКА.md", куда / "СПЕЦИФИКАЦИЯ.md")
    shutil.copytree(К / "примеры", куда / "примеры", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))


def сборка_linux(рабочий: Path) -> Path | None:
    cc = найти("gcc", "cc", "clang")
    if not cc:
        print("[пропуск] Linux: не найден C-компилятор"); return None
    exe = рабочий / "linux" / "miyur"
    exe.parent.mkdir(parents=True, exist_ok=True)
    r = run([cc, "-std=c11", "-O2", "-static", "-w", str(СЕМЯ), "-o", str(exe), "-lm"])
    if r.returncode:
        print("[пропуск] Linux: статическая сборка не удалась:", r.stderr[:300]); return None
    run(["strip", str(exe)])
    return exe


def сборка_windows(рабочий: Path) -> Path | None:
    cc = найти("x86_64-w64-mingw32-gcc")
    if not cc:
        print("[пропуск] Windows: нет x86_64-w64-mingw32-gcc (sudo apt install gcc-mingw-w64-x86-64)"); return None
    exe = рабочий / "windows" / "miyur.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    r = run([cc, "-std=c11", "-O2", "-static", "-w", str(СЕМЯ), "-o", str(exe), "-lm"])
    if r.returncode:
        print("[пропуск] Windows: сборка не удалась:", r.stderr[:300]); return None
    run(["x86_64-w64-mingw32-strip", str(exe)])
    return exe


def архив_linux(exe: Path, в: str, выход: Path) -> Path:
    корень = выход / "_tar" / f"miyur-{в}-linux-x86_64"
    shutil.rmtree(корень.parent, ignore_errors=True)
    (корень / "bin").mkdir(parents=True)
    shutil.copy2(exe, корень / "bin" / "miyur")
    os.symlink("miyur", корень / "bin" / "миюр")
    shutil.copy2(К / "сборка" / "установить.sh", корень / "установить.sh")
    os.chmod(корень / "установить.sh", 0o755)
    документы(корень / "документация")
    архив = выход / f"miyur-{в}-linux-x86_64.tar.gz"
    with tarfile.open(архив, "w:gz") as t:
        t.add(корень, arcname=корень.name)
    shutil.rmtree(корень.parent)
    return архив


def архив_windows(exe: Path, в: str, выход: Path) -> Path:
    корень = выход / "_zip" / f"miyur-{в}-windows-x86_64"
    shutil.rmtree(корень.parent, ignore_errors=True)
    корень.mkdir(parents=True)
    shutil.copy2(exe, корень / "miyur.exe")
    shutil.copy2(К / "сборка" / "установить.cmd", корень / "установить.cmd")
    документы(корень / "документация")
    архив = выход / f"miyur-{в}-windows-x86_64.zip"
    with zipfile.ZipFile(архив, "w", zipfile.ZIP_DEFLATED) as z:
        for п in sorted(корень.rglob("*")):
            if п.is_file():
                z.write(п, п.relative_to(корень.parent))
    shutil.rmtree(корень.parent)
    return архив


def пакет_deb(exe: Path, в: str, выход: Path) -> Path | None:
    if not найти("dpkg-deb"):
        print("[пропуск] .deb: нет dpkg-deb"); return None
    корень = выход / "_deb"
    shutil.rmtree(корень, ignore_errors=True)
    (корень / "DEBIAN").mkdir(parents=True)
    (корень / "usr" / "bin").mkdir(parents=True)
    shutil.copy2(exe, корень / "usr" / "bin" / "miyur")
    os.chmod(корень / "usr" / "bin" / "miyur", 0o755)
    os.symlink("miyur", корень / "usr" / "bin" / "миюр")
    док = корень / "usr" / "share" / "doc" / "miyur"
    документы(док)
    пример = корень / "usr" / "share" / "miyur"
    пример.mkdir(parents=True)
    shutil.move(str(док / "примеры"), пример / "примеры")
    размер = sum(п.stat().st_size for п in корень.rglob("*") if п.is_file()) // 1024
    (корень / "DEBIAN" / "control").write_text(
        f"Package: miyur\nVersion: {в}\nSection: devel\nPriority: optional\nArchitecture: amd64\n"
        f"Installed-Size: {размер}\nDepends: gcc | clang\nMaintainer: miyur <noreply@example.invalid>\n"
        "Description: русский язык программирования миюр (самоходный компилятор)\n"
        " Компилятор переводит программы в C и собирает их системным C-компилятором.\n"
        " Написан на самом миюр и компилирует сам себя.\n", encoding="utf-8")
    for п in корень.rglob("*"):
        if п.is_dir():
            os.chmod(п, 0o755)
    deb = выход / f"miyur_{в}_amd64.deb"
    r = run(["dpkg-deb", "--root-owner-group", "--build", str(корень), str(deb)])
    shutil.rmtree(корень)
    if r.returncode:
        print("[пропуск] .deb:", r.stderr[:300]); return None
    return deb


def пакет_rpm(exe: Path, в: str, выход: Path) -> Path | None:
    if not найти("rpmbuild"):
        print("[пропуск] .rpm: нет rpmbuild (sudo apt install rpm)"); return None
    верх = выход / "_rpm"
    shutil.rmtree(верх, ignore_errors=True)
    for д in ("BUILD", "RPMS", "SOURCES", "SPECS", "SRPMS", "BUILDROOT"):
        (верх / д).mkdir(parents=True)
    shutil.copy2(exe, верх / "SOURCES" / "miyur")
    документы(верх / "SOURCES" / "doc")
    spec = f"""Name:           miyur
Version:        {в}
Release:        1
Summary:        Russian programming language miyur (self-hosted compiler)
License:        Unspecified
BuildArch:      x86_64
Requires:       gcc

%global debug_package %{{nil}}
%global __os_install_post %{{nil}}
%global _build_id_links none

%description
Compiler for the Russian-language programming language miyur. It translates programs
to C and builds them with the system C compiler. Written in miyur itself.

%install
install -d %{{buildroot}}%{{_bindir}}
install -m 755 %{{_sourcedir}}/miyur %{{buildroot}}%{{_bindir}}/miyur
ln -s miyur %{{buildroot}}%{{_bindir}}/миюр
install -d %{{buildroot}}%{{_docdir}}/miyur
cp -r %{{_sourcedir}}/doc/. %{{buildroot}}%{{_docdir}}/miyur/
install -d %{{buildroot}}%{{_datadir}}/miyur
mv %{{buildroot}}%{{_docdir}}/miyur/примеры %{{buildroot}}%{{_datadir}}/miyur/

%files
%{{_bindir}}/miyur
%{{_bindir}}/миюр
%{{_docdir}}/miyur
%{{_datadir}}/miyur

%changelog
* Mon Jan 01 2024 miyur <noreply@example.invalid> - {в}-1
- Release {в}
"""
    (верх / "SPECS" / "miyur.spec").write_text(spec, encoding="utf-8")
    r = run(["rpmbuild", "-bb", "--define", f"_topdir {верх}", "--target", "x86_64-linux",
             str(верх / "SPECS" / "miyur.spec")])
    готовые = list((верх / "RPMS").rglob("*.rpm"))
    if r.returncode or not готовые:
        print("[пропуск] .rpm:", (r.stderr or r.stdout)[-400:]); shutil.rmtree(верх); return None
    цель = выход / готовые[0].name
    shutil.copy2(готовые[0], цель)
    shutil.rmtree(верх)
    return цель


def main() -> int:
    в = версия()
    выход = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else К / "dist"
    shutil.rmtree(выход, ignore_errors=True)
    выход.mkdir(parents=True)
    рабочий = выход / "_work"
    результаты: list[Path] = []
    lin = сборка_linux(рабочий)
    if lin:
        результаты.append(архив_linux(lin, в, выход))
        for п in (пакет_deb(lin, в, выход), пакет_rpm(lin, в, выход)):
            if п:
                результаты.append(п)
    win = сборка_windows(рабочий)
    if win:
        результаты.append(архив_windows(win, в, выход))
    shutil.rmtree(рабочий, ignore_errors=True)
    if not результаты:
        print("нечего публиковать"); return 1
    суммы = []
    for п in sorted(результаты):
        суммы.append(f"{hashlib.sha256(п.read_bytes()).hexdigest()}  {п.name}")
        print(f"  {п.name}  ({п.stat().st_size // 1024} КБ)")
    (выход / "SHA256SUMS").write_text("\n".join(суммы) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
