@echo off
rem Установка миюр из распакованного архива miyur-*-windows-x86_64.zip (без прав администратора).
rem Копирует miyur.exe в %LOCALAPPDATA%\miyur и добавляет этот каталог в PATH пользователя.
rem Для сборки программ нужен C-компилятор (MinGW-w64 gcc или LLVM clang) в PATH.
setlocal
chcp 65001 >nul
set "ЦЕЛЬ=%LOCALAPPDATA%\miyur"
if not exist "%ЦЕЛЬ%" mkdir "%ЦЕЛЬ%"
copy /y "%~dp0miyur.exe" "%ЦЕЛЬ%\miyur.exe" >nul || exit /b 1
if not exist "%ЦЕЛЬ%\документация" mkdir "%ЦЕЛЬ%\документация"
xcopy /e /i /y "%~dp0документация" "%ЦЕЛЬ%\документация" >nul
powershell -NoProfile -Command "$p=[Environment]::GetEnvironmentVariable('Path','User'); if(($p -split ';') -notcontains '%ЦЕЛЬ%'){[Environment]::SetEnvironmentVariable('Path',($p.TrimEnd(';')+';%ЦЕЛЬ%'),'User'); Write-Host 'каталог добавлен в PATH (откройте новое окно терминала)'}"
echo установлено: %ЦЕЛЬ%\miyur.exe
where gcc >nul 2>nul || where clang >nul 2>nul || echo внимание: не найден C-компилятор ^(MinGW-w64 gcc или LLVM clang^)
"%ЦЕЛЬ%\miyur.exe" версия
