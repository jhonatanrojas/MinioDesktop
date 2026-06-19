@echo off
REM ─────────────────────────────────────────────────────────────────────────
REM  build.bat — Empaqueta MinIO Desktop en un único .exe con PyInstaller
REM  Usa "python -m pip" y "python -m PyInstaller" para compatibilidad con
REM  entornos donde pip/pyinstaller no están directamente en el PATH
REM  (MSYS2, venv, conda, etc.)
REM ─────────────────────────────────────────────────────────────────────────

echo [1/3] Instalando dependencias de build...
python -m pip install customtkinter pillow pyinstaller

echo.
echo [2/3] Convirtiendo icono PNG a ICO...
python scripts\convert_icon.py

echo.
echo [3/3] Construyendo ejecutable...
python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "MinIO-Desktop" ^
    --icon "assets\icon.ico" ^
    --add-data "assets\icon.ico;assets" ^
    --hidden-import customtkinter ^
    main.py

echo.
echo [OK] Listo! El ejecutable se encuentra en: dist\MinIO-Desktop.exe
pause
