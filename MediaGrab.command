#!/bin/bash

# Pindah otomatis ke folder tempat file MediaGrab.command berada
cd "$(dirname "$0")"

echo "=========================================="
echo "   Menjalankan MediaGrab v2.0 (macOS)"
echo "=========================================="

# Beri izin eksekusi ke ffmpeg lokal jika ada di folder yang sama
if [ -f "./ffmpeg" ]; then
    chmod +x "./ffmpeg" 2>/dev/null
    xattr -d com.apple.quarantine "./ffmpeg" 2>/dev/null
    echo "[OK] FFmpeg lokal terdeteksi."
fi

# Jalankan server Flask menggunakan python3
if command -v python3 >/dev/null 2>&1; then
    echo "[OK] Menyalakan server MediaGrab..."
    python3 app.py
else
    echo "[ERROR] python3 belum terinstall di Mac ini."
    echo "Silakan install Python 3 terlebih dahulu."
    read -p "Tekan Enter untuk menutup..."
fi