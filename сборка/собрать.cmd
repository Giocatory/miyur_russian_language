@echo off
rem Сборка компилятора миюр из семени на Windows — без Python.
rem Нужен C-компилятор: MinGW-w64 (gcc) или LLVM clang в PATH.
rem   winget install MSYS2.MSYS2   (затем в MSYS2: pacman -S mingw-w64-x86_64-gcc)  либо  winget install LLVM.LLVM
rem Использование: сборка\собрать.cmd [каталог_результата]
setlocal
chcp 65001 >nul
set "КОРЕНЬ=%~dp0.."
set "ВЫХОД=%~1"
if "%ВЫХОД%"=="" set "ВЫХОД=%КОРЕНЬ%\build"
if not exist "%ВЫХОД%" mkdir "%ВЫХОД%"

set "СС=%MIYUR_CC%"
if "%СС%"=="" set "СС=%CC%"
if "%СС%"=="" (
    where gcc >nul 2>nul && set "СС=gcc"
)
if "%СС%"=="" (
    where clang >nul 2>nul && set "СС=clang"
)
if "%СС%"=="" (
    echo ошибка: не найден C-компилятор ^(gcc или clang^). Установите MinGW-w64 или LLVM.
    exit /b 1
)

echo == стадия 1: семя -^> компилятор ^(%СС%^)
%СС% -std=c11 -O2 -w "%КОРЕНЬ%\семя\миюр.c" -o "%ВЫХОД%\miyur.exe" -lm || exit /b 1

echo == стадия 2: компилятор собирает сам себя из исходников
"%ВЫХОД%\miyur.exe" перевести "%КОРЕНЬ%\компилятор\миюр.дмю" --целиком -о "%ВЫХОД%\stage2.c" || exit /b 1
%СС% -std=c11 -O2 -w "%ВЫХОД%\stage2.c" -o "%ВЫХОД%\miyur2.exe" -lm || exit /b 1

echo == проверка неподвижной точки
"%ВЫХОД%\miyur2.exe" перевести "%КОРЕНЬ%\компилятор\миюр.дмю" --целиком -о "%ВЫХОД%\stage3.c" || exit /b 1
fc /b "%ВЫХОД%\stage2.c" "%ВЫХОД%\stage3.c" >nul || (echo ОШИБКА: нет неподвижной точки & exit /b 1)
fc /b "%ВЫХОД%\stage2.c" "%КОРЕНЬ%\семя\миюр.c" >nul || (echo ОШИБКА: стадия 2 не совпадает с семенем & exit /b 1)
echo ок: семя == стадия 2 == стадия 3

move /y "%ВЫХОД%\miyur2.exe" "%ВЫХОД%\miyur.exe" >nul
del /q "%ВЫХОД%\stage2.c" "%ВЫХОД%\stage3.c" >nul 2>nul
echo готово: %ВЫХОД%\miyur.exe
"%ВЫХОД%\miyur.exe" версия
