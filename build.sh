#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────
# build.sh — Empaqueta MinIO Desktop en un único ejecutable con PyInstaller
# Funciona en Linux (y también en Windows con Git Bash / WSL).
# ─────────────────────────────────────────────────────────────────────────
set -euo pipefail

echo "[1/3] Instalando dependencias de build..."
python3 -m pip install --quiet customtkinter pillow pyinstaller

echo ""
echo "[2/3] Convirtiendo icono PNG a formatos necesarios..."
# El icono PNG se usa directamente en Linux (wm_iconphoto)
if [ ! -f assets/icon_src.png ]; then
    echo "[AVISO] No se encontró assets/icon_src.png"
fi

echo ""
echo "[3/3] Construyendo ejecutable..."
python3 -m PyInstaller \
    --onefile \
    --windowed \
    --name "MinIO-Desktop" \
    --icon "assets/icon_src.png" \
    --add-data "assets/icon.ico:assets" \
    --add-data "assets/icon_src.png:assets" \
    --hidden-import customtkinter \
    main.py

echo ""
echo "[OK] Listo! El ejecutable se encuentra en: dist/MinIO-Desktop"
echo "     (Necesitas tener 'mc' en el PATH o junto al binario)"
