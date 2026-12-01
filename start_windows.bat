@echo off
rem Launch AGNI by double click on Windows.
rem Finds Python, then runs start.py from this folder.
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 start.py
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python start.py
    ) else (
        echo Python not found. Install Python 3 from https://www.python.org/ and try again.
        pause
    )
)
