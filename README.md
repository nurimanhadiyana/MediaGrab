# MediaGrab v3.0 — Universal Media Downloader (Windows & macOS)

Aplikasi *local web downloader* modern untuk mengunduh foto, video, audio MP3 (320kbps), Instagram Carousel, hingga playlist YouTube / YouTube Music dari 1000+ situs (didukung oleh `yt-dlp` & `instaloader`).

Kini hadir di **v3.0** dengan dukungan penuh lintas platform (**Windows** menggunakan `MediaGrab.bat` & **macOS** menggunakan `MediaGrab.command`), serta deteksi otomatis FFmpeg lokal.

---

## Fitur Utama
- **Multi-Platform Universal:** Mendukung Instagram (Foto, Reels, Carousel), TikTok, YouTube, YouTube Music, X (Twitter), Reddit, Facebook, SoundCloud, dll.
- **Pilih Kualitas & Auto-Merge Audio:** Pilih resolusi video dari dropdown atau pilih **Audio Only • MP3 (320kbps)** melalui endpoint `/api/merge`.
- **Smart Filenames & Metadata:** Nama file otomatis rapi (judul asli untuk YouTube/TikTok, format `ig_username_shortcode` untuk Instagram).
- **Real-Time Progress Bar:** Pantau persentase (`0% → 100%`), kecepatan download, dan status penggabungan `ffmpeg`.
- **Mode Playlist & Download ZIP:** Unduh banyak slide Carousel atau seluruh isi playlist menjadi satu file `.zip`.
- **Built-in Updater:** Perbarui `yt-dlp` langsung dari tombol di panel **API Config**.
- **Auto-Detect FFmpeg Lokal:** Mendukung file binary `ffmpeg` / `ffmpeg.exe` yang diletakkan langsung satu folder dengan `app.py` (sangat praktis untuk pengguna Mac tanpa Homebrew).

---

## Struktur Proyek
```text
MediaGrab/
├── app.py               # Backend Flask API (/api/download, /api/merge, /api/download-zip, dll.)
├── index.html           # Antarmuka web modern (Tailwind CSS + Vanilla JS)
├── MediaGrab.bat        # Launcher sekali klik untuk Windows
├── MediaGrab.command    # Launcher sekali klik untuk macOS
├── requirements.txt     # Daftar library Python
├── .gitignore           # Aturan file yang diabaikan Git (termasuk cookies.txt)
└── README.md            # Dokumentasi & panduan penggunaan
```

---

## Panduan Instalasi

### A. Untuk Windows
1. **Install Python 3.10+**  
   Download dari [python.org](https://www.python.org/downloads/).  
   > **Penting:** Centang **"Add Python to PATH"** saat instalasi.
2. **Install FFmpeg** (Wajib untuk menggabungkan video HD + audio & konversi MP3)  
   Jalankan di PowerShell / CMD:
   ```powershell
   winget install Gyan.FFmpeg
   ```
   *(Atau download dari [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) dan taruh `ffmpeg.exe` di dalam folder `MediaGrab` sejajar dengan `app.py`.)*
3. **Clone / Download repository ini:**
   ```powershell
   git clone https://github.com/nurimanhadiyana/MediaGrab.git
   cd MediaGrab
   ```
4. **Install library Python:**
   ```powershell
   pip install -r requirements.txt
   ```
5. **Jalankan aplikasi:**
   Klik dua kali file **`MediaGrab.bat`** (atau jalankan `python app.py`).

---

### B. Untuk macOS (Mac)
1. **Install Python 3**  
   Pastikan `python3` sudah tersedia di Mac (`python3 --version`). Jika belum, unduh dari [python.org](https://www.python.org/downloads/macos/).
2. **Install FFmpeg (Pilih salah satu cara):**
   - **Cara 1 — Tanpa Homebrew & Tanpa Xcode (Paling Praktis):**
     1. Download build macOS dari [evermeet.cx/ffmpeg](https://evermeet.cx/ffmpeg/) (pilih versi *release*).
     2. Ekstrak file-nya lalu pindahkan 1 file bernama **`ffmpeg`** ke dalam folder **`MediaGrab`** (sejajar dengan `app.py`).
   - **Cara 2 — Menggunakan Homebrew:**
     ```bash
     brew install ffmpeg
     ```
3. **Clone / Download repository ini**, lalu masuk ke folder proyek lewat Terminal:
   ```bash
   cd ~/Downloads/MediaGrab
   ```
4. **Install library Python:**
   ```bash
   pip3 install -r requirements.txt
   ```
5. **Aktivasi Launcher `MediaGrab.command` (Cukup dilakukan SEKALI saja di awal):**
   Jalankan perintah ini di Terminal (di dalam folder `MediaGrab`):
   ```bash
   sed -i '' 's/\r$//' MediaGrab.command && xattr -d com.apple.quarantine MediaGrab.command && chmod +x MediaGrab.command
   ```
6. **Jalankan aplikasi:**
   Seterusnya kamu cukup **klik dua kali `MediaGrab.command`** dari Finder!

---

## Cara Menghubungkan ke Backend Lokal
1. Browser akan terbuka otomatis saat server dinyalakan. Pastikan indikator di pojok kiri bawah berwarna hijau (**Server Nyala**).
2. Klik tombol **API Config** di pojok kanan atas.
3. Isi **URL Endpoint API** dengan:
   ```text
   http://localhost:5000/api/download
   ```
   *(Jika mengganti port ke `5001`, sesuaikan menjadi `http://localhost:5001/api/download`.)*
4. Klik **Simpan Pengaturan**. Status di kanan atas akan berubah menjadi **API Terhubung**.

---

## Troubleshooting (Solusi Masalah Umum)

### 1. macOS: Error 403 (Access Denied) saat membuka `localhost:5000`
- **Penyebab:** Port `5000` di macOS secara default dipakai oleh layanan **AirPlay Receiver** bawaan Apple.
- **Solusi:**
  - Matikan AirPlay Receiver di **System Settings → General → AirDrop & Handoff → AirPlay Receiver (Off)**.
  - *Alternatif:* Ubah port di baris paling bawah `app.py` menjadi `port=5001`, lalu sesuaikan URL di **API Config** menjadi `http://localhost:5001/api/download`.

### 2. Error `404` pada `/api/merge` saat klik Download
- **Penyebab:** Versi `app.py` lama belum memiliki route `/api/merge` atau browser masih menyimpan cache `index.html` lama.
- **Solusi:** Pastikan menggunakan `app.py` terbaru (v3.0), lalu lakukan *hard refresh* browser (`Ctrl + Shift + R` di Windows atau `Cmd + Shift + R` di Mac).

### 3. Error `You have requested merging of multiple formats but ffmpeg is not installed`
- **Penyebab:** `ffmpeg` belum terpasang atau belum terdeteksi oleh `yt-dlp`.
- **Solusi:** Letakkan file `ffmpeg` (macOS) atau `ffmpeg.exe` (Windows) langsung di dalam folder **`MediaGrab`** sejajar dengan `app.py`. Backend `app.py` v3.0 akan otomatis mendeteksinya.

### 4. macOS: Pop-up `"MediaGrab.command" Not Opened / Apple could not verify`
- **Penyebab:** Keamanan Gatekeeper macOS memblokir skrip yang diunduh dari internet.
- **Solusi:** Jalankan sekali di Terminal (di dalam folder `MediaGrab`):
  ```bash
  xattr -d com.apple.quarantine MediaGrab.command && chmod +x MediaGrab.command
  ```
  *(Atau buka **System Settings → Privacy & Security → Open Anyway**).*

### 5. macOS: Error `bad interpreter: /bin/bash^M: no such file or directory`
- **Penyebab:** File `MediaGrab.command` tersimpan dengan format *line ending* Windows (**CRLF**), bukan Unix (**LF**).
- **Solusi:** Bersihkan karakter `\r` dengan menjalankan sekali di Terminal (di dalam folder `MediaGrab`):
  ```bash
  sed -i '' 's/\r$//' MediaGrab.command
  ```
  *(Untuk pengembang di Windows: ubah pengaturan *line ending* di kanan bawah VS Code dari `CRLF` menjadi `LF` sebelum melakukan `git push`.)*

---

## Catatan Penggunaan
- Jika Instagram/YouTube membatasi akses sementara, kamu bisa menaruh file `cookies.txt` (hasil export ekstensi browser) di folder yang sama dengan `app.py`.
- File `cookies.txt` sudah masuk daftar `.gitignore` sehingga aman dan tidak akan ikut ter-upload ke GitHub.
- Gunakan hanya untuk mengunduh konten milik sendiri atau dengan izin pemilik.