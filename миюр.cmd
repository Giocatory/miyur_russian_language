@echo off
chcp 65001 >nul
rem До появления полного нативного CLI используем проверенный Python-bootstrap.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0bootstrap\main.py" %*
  exit /b %errorlevel%
)
python "%~dp0bootstrap\main.py" %*
exit /b %errorlevel%
