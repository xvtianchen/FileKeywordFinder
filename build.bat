@echo off
REM FileKeywordFinder - Build single-file EXE
REM Run this from the project root folder

echo ============================================
echo  FileKeywordFinder - Build EXE
echo ============================================
echo.

pip install -r requirements.txt pyinstaller -q
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo Building EXE...
python -m PyInstaller --onefile --windowed --name FileKeywordFinder --hidden-import ttkbootstrap --collect-data ttkbootstrap --distpath .\dist --clean file_keyword_finder.py

if %errorlevel% neq 0 (
    echo ERROR: Build failed
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Build complete!
echo  EXE location: dist\FileKeywordFinder.exe
echo ============================================
pause