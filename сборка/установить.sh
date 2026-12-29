#!/bin/sh
# Установка миюр из распакованного архива miyur-*-linux-x86_64.tar.gz.
#   sh установить.sh                 -> ~/.local/bin (без прав администратора)
#   sudo sh установить.sh /usr/local -> системно
# Нужен C-компилятор для сборки программ: Ubuntu: sudo apt install gcc; Fedora: sudo dnf install gcc
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:-"$HOME/.local"}
install -d "$PREFIX/bin" "$PREFIX/share/miyur"
install -m 755 "$HERE/bin/miyur" "$PREFIX/bin/miyur"
ln -sf miyur "$PREFIX/bin/миюр"
cp -r "$HERE/документация/." "$PREFIX/share/miyur/"
echo "установлено: $PREFIX/bin/miyur (и псевдоним миюр)"
case ":$PATH:" in
    *":$PREFIX/bin:"*) ;;
    *) echo "добавьте в PATH: export PATH=\"$PREFIX/bin:\$PATH\"" ;;
esac
if ! command -v cc >/dev/null 2>&1 && ! command -v gcc >/dev/null 2>&1 && ! command -v clang >/dev/null 2>&1; then
    echo "внимание: не найден C-компилятор (sudo apt install gcc | sudo dnf install gcc)" >&2
fi
"$PREFIX/bin/miyur" версия
