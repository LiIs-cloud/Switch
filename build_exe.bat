@echo off
cd /d "%~dp0"
set PYTHONUSERBASE=%CD%\py-libs
python -m PyInstaller --onefile --noconsole --log-level ERROR --noconfirm --paths "py-libs\Python314\site-packages" --collect-all customtkinter --collect-all PIL --add-data "ffmpeg.exe;." --hidden-import PIL._tkinter_finder --hidden-import docx --hidden-import fitz --hidden-import pptx --hidden-import pydub --name "Switch" main.py
echo Build complete!
pause
