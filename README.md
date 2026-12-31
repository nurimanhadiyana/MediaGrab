# MediaGrab v2.0 — Universal Media Downloader

Aplikasi *local web downloader* modern untuk mengunduh foto, video, audio MP3 (320kbps), Instagram Carousel, hingga playlist YouTube / YouTube Music dari 1000+ situs (didukung oleh `yt-dlp` & `instaloader`).

## Fitur Utama
- **Multi-Platform Universal:** Mendukung Instagram (Foto, Reels, Carousel), TikTok, YouTube, YouTube Music, X (Twitter), Reddit, Facebook, SoundCloud, dll.
- **Pilih Kualitas & Auto-Merge Audio:** Pilih resolusi video dari dropdown atau pilih **Audio Only • MP3 (320kbps)**.
- **Smart Filenames & Metadata:** Nama file otomatis rapi (judul asli untuk YouTube/TikTok, format `ig_username_shortcode` untuk Instagram).
- **Real-Time Progress Bar:** Pantau persentase (`0% → 100%`), kecepatan download, dan status penggabungan `ffmpeg`.
- **Mode Playlist & Download ZIP:** Unduh banyak slide Carousel atau seluruh isi playlist menjadi satu file `.zip`.
- **Built-in Updater:** Perbarui `yt-dlp` langsung dari tombol di panel **API Config**.

---

## Prasyarat (Wajib Di-install Terlebih Dahulu)

Sebelum menjalankan aplikasi, pastikan **Python 3.10+** dan **FFmpeg** sudah terpasang di perangkat kamu:

### Windows
1. **Python 3.10+**  
   Download dari [python.org](https://www.python.org/downloads/).  
   > **Penting:** Saat proses instalasi di Windows, pastikan mencentang **"Add Python to PATH"**.

2. **FFmpeg** (Wajib untuk menggabungkan video HD + audio dan konversi MP3)  
   - Install via Winget di PowerShell / CMD:
     ```bash
     winget install Gyan.FFmpeg
     ```
   - Atau download manual dari [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) lalu tambahkan folder `bin` ke *Environment Variables (PATH)*.

### macOS (Mac)
1. Install Python & FFmpeg sekaligus lewat Terminal menggunakan [Homebrew](https://brew.sh/):
   ```bash
   brew install python ffmpeg
   ```

---

## Cara Install & Menjalankan

1. **Download / Clone repository ini:**
   ```bash
   git clone https://github.com/nurimanhadiyana/MediaGrab.git
   cd MediaGrab
   ```
   *(Atau klik tombol hijau **Code → Download ZIP**, lalu ekstrak ke folder di PC/Mac.)*

2. **Install library Python yang dibutuhkan:**
   - **Windows:**
     ```bash
     pip install -r requirements.txt
     ```
   - **macOS:**
     ```bash
     pip3 install -r requirements.txt
     ```

3. **Jalankan aplikasi:**
   - **Windows:** Klik 2x file **`MediaGrab.bat`**, atau jalankan lewat terminal:
     ```bash
     python app.py
     ```
   - **macOS:** Jalankan lewat Terminal (di dalam folder `MediaGrab`):
     ```bash
     python3 app.py
     ```
   Browser akan terbuka otomatis. Pastikan indikator di pojok kiri bawah berwarna hijau (**Server Nyala**).

4. **Hubungkan ke Backend Lokal:**
   - Klik tombol **API Config** di pojok kanan atas.
   - Isi **URL Endpoint API** dengan:
     ```
     http://localhost:5000/api/download
     ```
   - Klik **Simpan Pengaturan**. Status di kanan atas akan berubah menjadi **API Terhubung**.
