@echo off
rem Builds VibeDMX.exe in this folder
cd /d "%~dp0"
taskkill /F /IM VibeDMX.exe 2>nul
py -m PyInstaller --clean --noconfirm --noconsole --onefile --exclude-module=tkinter --collect-all=soundcard --add-data="ui.html;." --icon="icon.ico" --hidden-import=usb.backend.libusb0 --collect-all=libusb_package --name=VibeDMX app.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
copy /Y dist\VibeDMX.exe VibeDMX.exe
echo Done: VibeDMX.exe
pause
