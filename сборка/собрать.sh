#!/bin/sh
# Сборка компилятора миюр из семени — без Python. Нужен только C-компилятор.
#   Ubuntu/Debian: sudo apt install gcc      Fedora/RHEL: sudo dnf install gcc      macOS: xcode-select --install
# Использование: sh сборка/собрать.sh [каталог_результата]   (по умолчанию ./build)
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-"$ROOT/build"}
mkdir -p "$OUT"

CCOM=${MIYUR_CC:-${CC:-}}
if [ -z "$CCOM" ]; then
    for c in cc gcc clang; do
        if command -v "$c" >/dev/null 2>&1; then CCOM=$c; break; fi
    done
fi
if [ -z "$CCOM" ]; then
    echo "ошибка: не найден C-компилятор (gcc или clang)." >&2
    echo "  Ubuntu/Debian: sudo apt install gcc" >&2
    echo "  Fedora:        sudo dnf install gcc" >&2
    exit 1
fi

echo "== стадия 1: семя -> компилятор ($CCOM)"
"$CCOM" -std=c11 -O2 -w "$ROOT/семя/миюр.c" -o "$OUT/miyur" -lm

echo "== стадия 2: компилятор собирает сам себя из исходников"
"$OUT/miyur" перевести "$ROOT/компилятор/миюр.дмю" --целиком -о "$OUT/stage2.c"
"$CCOM" -std=c11 -O2 -w "$OUT/stage2.c" -o "$OUT/miyur2" -lm

echo "== проверка неподвижной точки"
"$OUT/miyur2" перевести "$ROOT/компилятор/миюр.дмю" --целиком -о "$OUT/stage3.c"
if cmp -s "$OUT/stage2.c" "$OUT/stage3.c" && cmp -s "$OUT/stage2.c" "$ROOT/семя/миюр.c"; then
    echo "ок: семя == стадия 2 == стадия 3 (компилятор воспроизводит сам себя)"
else
    echo "ОШИБКА: самосборка не дала неподвижной точки" >&2
    exit 1
fi
mv -f "$OUT/miyur2" "$OUT/miyur"
rm -f "$OUT/stage2.c" "$OUT/stage3.c"
echo "готово: $OUT/miyur"
"$OUT/miyur" версия
