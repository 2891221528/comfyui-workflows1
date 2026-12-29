@echo off
setlocal
cd /d "%~dp0"
python -c "import PIL,tkinter" >nul 2>&1
if errorlevel 1 (
 echo Python with Pillow and Tk is required.
 pause
 exit /b 1
)
start "" pythonw.exe -B "%~dp0desk.py"
