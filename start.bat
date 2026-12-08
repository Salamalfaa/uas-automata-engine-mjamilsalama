@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 goto check_python
py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul
if errorlevel 1 goto check_python
py -3 python\server.py --open
exit /b

:check_python
where python >nul 2>nul
if errorlevel 1 goto missing_python
python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul
if errorlevel 1 goto missing_python
python python\server.py --open
exit /b

:missing_python
echo Python 3.8 atau lebih baru tidak ditemukan. Instal Python dan pastikan tersedia di PATH.
pause
exit /b 1
