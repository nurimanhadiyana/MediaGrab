from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import instaloader
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
import zipfile

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

app = Flask(__name__)
CORS(app)

L = instaloader.Instaloader()

# Penyimpanan status progres download real-time berdasarkan job_id
DOWNLOAD_PROGRESS = {}


def get_local_ffmpeg():
    """Mencari binary ffmpeg lokal di folder yang sama dengan app.py (untuk Windows/macOS tanpa Homebrew)."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for name in ('ffmpeg.exe', 'ffmpeg'):
        candidate = os.path.join(base_dir, name)
        if os.path.exists(candidate):
            return candidate
    return None


def make_progress_hook(job_id):
    """Membuat hook yt-dlp untuk memperbarui progres download real-time."""
    def hook(d):
        if not job_id:
            return
        status = d.get('status')
        if status == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes') or 0
            percent = (downloaded / total * 100.0) if total > 0 else 0.0
            speed = d.get('speed') or 0
            if speed >= 1024 * 1024:
                speed_str = f"{speed / (1024 * 1024):.1f} MB/s"
            elif speed >= 1024:
                speed_str = f"{speed / 1024:.0f} KB/s"
            else:
                speed_str = ""
            eta = d.get('eta')
            eta_str = f"{int(eta)} dtk" if eta is not None else ""
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'downloading',
                'percent': round(min(percent, 99.0), 1),
                'speed': speed_str,
                'eta': eta_str,
                'message': 'Mengunduh media...'
            }
        elif status == 'finished':
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'processing',
                'percent': 99.0,
                'speed': '',
                'eta': '',
                'message': 'Menggabungkan audio & video (ffmpeg)...'
            }
    return hook


def sanitize_filename(name, max_len=100):
    """Membersihkan karakter terlarang Windows dari nama file."""
    if not name:
        return 'mediagrab_media'
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', str(name))
    cleaned = re.sub(r'\s+', ' ', cleaned).strip().strip('.')
    if not cleaned:
        return 'mediagrab_media'
    return cleaned[:max_len].strip()


@app.route('/api/ping', methods=['GET'])
def ping():
    """Endpoint cek status server untuk indikator real-time di frontend."""
    return jsonify({'status': 'online'}), 200


@app.route('/api/update-ytdlp', methods=['POST'])
def update_ytdlp():
    """Endpoint untuk memperbarui package yt-dlp langsung dari antarmuka web."""
    try:
        print("[IGGrab] Menjalankan update yt-dlp...")
        proc = subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '-U', 'yt-dlp'],
            capture_output=True,
            text=True,
            timeout=120
        )
        if proc.returncode != 0:
            err_msg = (proc.stderr or proc.stdout or 'Gagal memperbarui yt-dlp.').strip()
            print(f"[IGGrab] Update yt-dlp gagal: {err_msg}")
            return jsonify({'status': 'error', 'error': err_msg}), 500

        # Ambil nomor versi yt-dlp terbaru setelah update
        ver_proc = subprocess.run(
            [sys.executable, '-c', 'import yt_dlp; print(yt_dlp.version.__version__)'],
            capture_output=True,
            text=True,
            timeout=15
        )
        version = ver_proc.stdout.strip() if ver_proc.returncode == 0 else 'terbaru'
        print(f"[IGGrab] Update yt-dlp selesai! Versi saat ini: {version}")
        return jsonify({
            'status': 'updated',
            'version': version,
            'message': f'yt-dlp berhasil diperbarui ke versi {version}! Restart IGGrab.bat agar versi baru aktif sepenuhnya.'
        }), 200
    except subprocess.TimeoutExpired:
        return jsonify({'status': 'error', 'error': 'Proses update melebihi batas waktu (timeout).'}), 500
    except Exception as e:
        print(f"[IGGrab] Update yt-dlp error: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@app.route('/api/progress', methods=['GET'])
def get_progress():
    """Endpoint untuk membaca progres download real-time berdasarkan job_id."""
    job_id = request.args.get('job_id', '').strip()
    if not job_id or job_id not in DOWNLOAD_PROGRESS:
        return jsonify({
            'status': 'idle',
            'percent': 0,
            'speed': '',
            'eta': '',
            'message': 'Menyiapkan download...'
        }), 200
    return jsonify(DOWNLOAD_PROGRESS[job_id]), 200


@app.route('/api/shutdown', methods=['POST', 'GET'])
def shutdown():
    """Endpoint untuk mematikan server dan menutup terminal otomatis saat tab ditutup."""
    def stop_server():
        time.sleep(0.5)
        os._exit(0)
    threading.Thread(target=stop_server).start()
    return jsonify({'status': 'shutting down'}), 200


def _extract_video_data(info):
    """Helper untuk mengekstrak URL terbaik dan daftar opsi kualitas dari objek info yt-dlp."""
    formats = info.get('formats') or []
    res_list = sorted({f"{f.get('width')}x{f.get('height')}" for f in formats if f.get('width') and f.get('height')})
    print(f"[IGGrab] Resolusi tersedia dari Instagram: {res_list}")
    best_fmt = None

    # 1. Prioritaskan format mp4 yang punya video + audio sekaligus
    combined = [
        f for f in formats
        if f.get('url') and f.get('ext') == 'mp4'
        and f.get('vcodec') not in (None, 'none')
        and f.get('acodec') not in (None, 'none')
    ]
    if combined:
        best_fmt = max(combined, key=lambda f: (f.get('height') or 0, f.get('tbr') or 0))

    # 2. Jika tidak ada atau masih rendah, cek semua format video mp4 tertinggi (DASH)
    video_only = [
        f for f in formats
        if f.get('url') and f.get('ext') == 'mp4'
        and f.get('vcodec') not in (None, 'none')
    ]
    if video_only:
        top_video = max(video_only, key=lambda f: (f.get('height') or 0, f.get('tbr') or 0))
        if not best_fmt or (top_video.get('height') or 0) > (best_fmt.get('height') or 0):
            best_fmt = top_video

    if not best_fmt:
        # Fallback jika media hanya berupa audio (misal beberapa trek YouTube Music)
        audio_only = [
            f for f in formats
            if f.get('url') and f.get('acodec') not in (None, 'none')
        ]
        if audio_only:
            best_fmt = max(audio_only, key=lambda f: f.get('abr') or f.get('tbr') or 0)
        else:
            best_fmt = info

    # Kumpulkan semua opsi kualitas video + opsi Audio Only (MP3) untuk dropdown
    seen_keys = set()
    options = []
    candidates = sorted(
        [f for f in formats if f.get('url') and f.get('vcodec') not in (None, 'none')],
        key=lambda f: (f.get('height') or 0, f.get('tbr') or 0),
        reverse=True
    )
    for f in candidates:
        w = f.get('width')
        h = f.get('height')
        has_audio = f.get('acodec') not in (None, 'none')
        res_text = f"{w}x{h}" if w and h else "BEST"
        key = (res_text, has_audio)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        audio_tag = "Audio" if has_audio else "Auto Audio (Merge)"
        options.append({
            'url': f['url'],
            'resolution': res_text,
            'height': h or 0,
            'mode': 'video',
            'label': f"{res_text} • {audio_tag}"
        })

    # Tambahkan opsi khusus Audio Only (MP3) untuk YouTube / YouTube Music / video lainnya
    options.append({
        'url': best_fmt.get('url', ''),
        'resolution': 'MP3',
        'height': 0,
        'mode': 'audio',
        'label': 'Audio Only • MP3 (320kbps)'
    })

    video_url = best_fmt.get('url')
    width = best_fmt.get('width')
    height = best_fmt.get('height')
    if not video_url:
        return None

    is_audio_only = best_fmt.get('vcodec') in (None, 'none')
    res_label = "AUDIO" if is_audio_only else (f"{width}x{height}" if width and height else "BEST")
    print(f"[IGGrab] Media terbaik ditemukan: {res_label} | Total opsi dropdown: {len(options)}")
    return {
        'url': video_url,
        'thumbnail': info.get('thumbnail', ''),
        'type': 'audio' if is_audio_only else 'video',
        'resolution': res_label,
        'formats': options,
        'username': info.get('uploader') or info.get('channel') or 'media',
        'caption': info.get('title') or info.get('description') or ''
    }


def get_best_video_ytdlp(url, playlist=False):
    """Mengambil URL dan resolusi video terbaik (atau seluruh playlist jika playlist=True)."""
    if yt_dlp is None:
        print("[IGGrab] yt-dlp belum terinstall! Jalankan: pip install yt-dlp")
        return None
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'noplaylist': not playlist,
    }
    if playlist:
        ydl_opts['extract_flat'] = False
    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return None
            if playlist and info.get('entries'):
                items = []
                for entry in info.get('entries'):
                    if not entry:
                        continue
                    vdata = _extract_video_data(entry)
                    if vdata:
                        vdata['source_url'] = entry.get('webpage_url') or entry.get('url') or url
                        items.append(vdata)
                if items:
                    return {
                        'is_playlist': True,
                        'username': info.get('uploader') or info.get('channel') or 'playlist',
                        'caption': info.get('title') or 'Playlist',
                        'items': items
                    }
            data = _extract_video_data(info)
            if data:
                data['source_url'] = info.get('webpage_url') or url
            return data
    except Exception as e:
        print(f"[IGGrab] yt-dlp error: {e}")
        return None


def get_carousel_videos_ytdlp(url):
    """Mengambil daftar opsi kualitas untuk semua video di dalam postingan Carousel."""
    if yt_dlp is None:
        return []
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
    }
    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return []
            entries = info.get('entries') or [info]
            videos = []
            for entry in entries:
                if entry and entry.get('vcodec') != 'none' and (entry.get('formats') or entry.get('url')):
                    data = _extract_video_data(entry)
                    if data:
                        videos.append(data)
            return videos
    except Exception as e:
        print(f"[IGGrab] yt-dlp carousel error: {e}")
        return []


@app.route('/api/download-zip', methods=['POST'])
def download_zip():
    """Mengunduh banyak media (Carousel / Playlist) dan membungkusnya menjadi satu file .zip."""
    data = request.get_json(silent=True) or {}
    items = data.get('items') or []
    zip_name = sanitize_filename(data.get('title') or 'mediagrab_batch', 60)
    mode = (data.get('mode') or 'video').strip().lower()
    job_id = (data.get('job_id') or '').strip()

    if not items:
        return jsonify({'error': 'Tidak ada item untuk diunduh'}), 400

    tmp_dir = tempfile.mkdtemp(prefix='iggrab_zip_')
    files_dir = os.path.join(tmp_dir, 'files')
    os.makedirs(files_dir, exist_ok=True)
    zip_path = os.path.join(tmp_dir, f"{zip_name}.zip")
    total = len(items)
    local_ffmpeg = get_local_ffmpeg()

    def update_zip_progress(idx, msg, pct=None):
        if not job_id:
            return
        percent = pct if pct is not None else round((idx / max(total, 1)) * 95.0, 1)
        DOWNLOAD_PROGRESS[job_id] = {
            'status': 'downloading',
            'percent': min(percent, 99.0),
            'speed': f"{idx}/{total} item",
            'eta': '',
            'message': msg
        }

    try:
        update_zip_progress(0, f'Menyiapkan ZIP ({total} media)...', 1.0)
        saved_files = []

        for idx, item in enumerate(items, start=1):
            item_type = (item.get('type') or 'image').lower()
            item_url = (item.get('url') or '').strip()
            source_url = (item.get('source_url') or '').strip()
            raw_fname = item.get('filename') or f"media_{idx}"
            base_fname = sanitize_filename(os.path.splitext(raw_fname)[0], 70)

            update_zip_progress(idx - 1, f'Mengunduh item {idx}/{total}...')

            if item_type == 'image' and item_url:
                out_file = os.path.join(files_dir, f"{idx:02d}_{base_fname}.jpg")
                try:
                    req = urllib.request.Request(item_url, headers={'User-Agent': 'Mozilla/5.0'})
                    with urllib.request.urlopen(req, timeout=30) as resp, open(out_file, 'wb') as f:
                        f.write(resp.read())
                    saved_files.append(out_file)
                except Exception as e:
                    print(f"[IGGrab] ZIP image error ({idx}): {e}")
            elif (item_type in ('video', 'audio')) and yt_dlp is not None:
                target_url = source_url or item_url
                if not target_url:
                    continue
                is_audio = (mode == 'audio') or (item_type == 'audio')
                ext_target = '.mp3' if is_audio else '.mp4'
                out_tmpl = os.path.join(files_dir, f"{idx:02d}_{base_fname}.%(ext)s")
                ydl_opts = {
                    'outtmpl': out_tmpl,
                    'noplaylist': True,
                    'quiet': True,
                    'no_warnings': True,
                }
                if local_ffmpeg:
                    ydl_opts['ffmpeg_location'] = local_ffmpeg
                if is_audio:
                    ydl_opts['format'] = 'bestaudio/best'
                    ydl_opts['postprocessors'] = [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '320',
                    }]
                else:
                    ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best'
                    ydl_opts['merge_output_format'] = 'mp4'
                if os.path.exists('cookies.txt'):
                    ydl_opts['cookiefile'] = 'cookies.txt'
                try:
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([target_url])
                    # Cari file hasil download item ini
                    for fname in os.listdir(files_dir):
                        if fname.startswith(f"{idx:02d}_{base_fname}") and fname.endswith(ext_target):
                            saved_files.append(os.path.join(files_dir, fname))
                            break
                except Exception as e:
                    print(f"[IGGrab] ZIP media error ({idx}): {e}")

        if not saved_files:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            if job_id:
                DOWNLOAD_PROGRESS[job_id] = {
                    'status': 'error',
                    'percent': 0,
                    'speed': '',
                    'eta': '',
                    'message': 'Gagal mengunduh item untuk ZIP.'
                }
            return jsonify({'error': 'Tidak ada file yang berhasil diunduh untuk ZIP.'}), 500

        update_zip_progress(total, 'Mengompres file menjadi .zip...', 98.0)
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for fpath in saved_files:
                zf.write(fpath, arcname=os.path.basename(fpath))

        @after_this_request
        def cleanup(response):
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass
            return response

        if job_id:
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'finished',
                'percent': 100.0,
                'speed': f"{len(saved_files)}/{total} file",
                'eta': '',
                'message': 'ZIP selesai! Mengirim ke browser...'
            }

        return send_file(zip_path, as_attachment=True, download_name=f"{zip_name}.zip", mimetype='application/zip')
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        if job_id:
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'error',
                'percent': 0,
                'speed': '',
                'eta': '',
                'message': str(e)
            }
        print(f"[IGGrab] ZIP error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/download', methods=['GET', 'POST'])
def get_ig_media():
    """Mengambil metadata dan daftar URL gambar HD / video dari Instagram, TikTok, atau YouTube."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        url = data.get('url', '').strip()
        is_playlist = bool(data.get('playlist', False))
    else:
        url = request.args.get('url', '').strip()
        is_playlist = request.args.get('playlist', '').lower() in ('1', 'true', 'yes')

    if not url:
        return jsonify({'error': 'URL tidak boleh kosong'}), 400

    # Cek apakah link berasal dari Instagram
    ig_match = re.search(r'instagram\.com/(?:[^/]+/)?(?:p|reels?|tv)/([^/?#&]+)', url, re.IGNORECASE)
    if not ig_match:
        # Untuk TikTok, YouTube, atau platform lain yang didukung yt-dlp
        best_vid = get_best_video_ytdlp(url, playlist=is_playlist)
        if not best_vid:
            return jsonify({'error': 'Gagal mengambil video dari tautan tersebut. Pastikan link publik & yt-dlp terbaru.'}), 400
        if best_vid.get('is_playlist'):
            return jsonify({
                'username': best_vid.get('username', 'playlist'),
                'caption': best_vid.get('caption', 'Playlist'),
                'images': [{
                    'url': item['url'],
                    'source_url': item.get('source_url', url),
                    'title': item.get('caption', ''),
                    'thumbnail': item['thumbnail'],
                    'type': item.get('type', 'video'),
                    'resolution': item['resolution'],
                    'formats': item.get('formats', [])
                } for item in best_vid.get('items', [])]
            })
        return jsonify({
            'username': best_vid.get('username', 'media'),
            'caption': best_vid.get('caption', ''),
            'images': [{
                'url': best_vid['url'],
                'source_url': best_vid.get('source_url', url),
                'title': best_vid.get('caption', ''),
                'thumbnail': best_vid['thumbnail'],
                'type': best_vid.get('type', 'video'),
                'resolution': best_vid['resolution'],
                'formats': best_vid.get('formats', [])
            }]
        })

    shortcode = ig_match.group(1)

    try:
        post = instaloader.Post.from_shortcode(L.context, shortcode)
        media_list = []

        if post.typename == 'GraphSidecar':
            nodes = list(post.get_sidecar_nodes())
            has_video = any(n.is_video for n in nodes)
            ytdlp_videos = get_carousel_videos_ytdlp(url) if has_video else []
            vid_idx = 0

            for node in nodes:
                if node.is_video:
                    if vid_idx < len(ytdlp_videos):
                        v = ytdlp_videos[vid_idx]
                        vid_idx += 1
                        media_list.append({
                            'url': v['url'],
                            'thumbnail': v['thumbnail'] or node.display_url,
                            'type': 'video',
                            'resolution': v['resolution'],
                            'formats': v.get('formats', [])
                        })
                    else:
                        media_list.append({
                            'url': node.video_url,
                            'thumbnail': node.display_url,
                            'type': 'video',
                            'resolution': 'MP4'
                        })
                else:
                    media_list.append({
                        'url': node.display_url,
                        'thumbnail': node.display_url,
                        'type': 'image',
                        'resolution': 'HD'
                    })
        else:
            if post.is_video:
                best_vid = get_best_video_ytdlp(url)
                if best_vid:
                    media_list.append({
                        'url': best_vid['url'],
                        'thumbnail': best_vid['thumbnail'] or post.url,
                        'type': 'video',
                        'resolution': best_vid['resolution'],
                        'formats': best_vid.get('formats', [])
                    })
                else:
                    media_list.append({
                        'url': post.video_url,
                        'thumbnail': post.url,
                        'type': 'video',
                        'resolution': 'MP4'
                    })
            else:
                media_list.append({
                    'url': post.url,
                    'thumbnail': post.url,
                    'type': 'image',
                    'resolution': 'HD'
                })

        return jsonify({
            'username': post.owner_username,
            'caption': post.caption or '',
            'images': media_list
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/merge', methods=['GET'])
def merge_and_download():
    """Mengunduh video + auto-merge audio (atau konversi ke MP3) dengan progres real-time."""
    url = request.args.get('url', '').strip()
    mode = request.args.get('mode', 'video').strip().lower()
    height_str = request.args.get('height', '').strip()
    job_id = request.args.get('job_id', '').strip()

    if not url:
        return jsonify({'error': 'URL tidak boleh kosong'}), 400

    if yt_dlp is None:
        return jsonify({'error': 'yt-dlp belum terinstall'}), 500

    tmp_dir = tempfile.mkdtemp(prefix='iggrab_merge_')
    out_tmpl = os.path.join(tmp_dir, '%(title).80s.%(ext)s')
    local_ffmpeg = get_local_ffmpeg()

    ydl_opts = {
        'outtmpl': out_tmpl,
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'progress_hooks': [make_progress_hook(job_id)],
    }

    if local_ffmpeg:
        ydl_opts['ffmpeg_location'] = local_ffmpeg

    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'

    if mode == 'audio':
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',
        }]
        target_ext = '.mp3'
        mimetype = 'audio/mpeg'
    else:
        if height_str.isdigit() and int(height_str) > 0:
            h = int(height_str)
            ydl_opts['format'] = f'bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={h}]+bestaudio/best[height<={h}]/best'
        else:
            ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best'
        ydl_opts['merge_output_format'] = 'mp4'
        target_ext = '.mp4'
        mimetype = 'video/mp4'

    try:
        if job_id:
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'downloading',
                'percent': 0.0,
                'speed': '',
                'eta': '',
                'message': 'Menyiapkan download...'
            }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        downloaded_file = None
        for fname in os.listdir(tmp_dir):
            if fname.lower().endswith(target_ext):
                downloaded_file = os.path.join(tmp_dir, fname)
                break
        if not downloaded_file:
            all_files = [os.path.join(tmp_dir, f) for f in os.listdir(tmp_dir)]
            if all_files:
                downloaded_file = all_files[0]

        if not downloaded_file:
            raise Exception('File hasil download tidak ditemukan.')

        title = sanitize_filename(info.get('title') if info else 'mediagrab_media', 80)
        download_name = f"{title}{os.path.splitext(downloaded_file)[1]}"

        @after_this_request
        def cleanup(response):
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass
            return response

        if job_id:
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'finished',
                'percent': 100.0,
                'speed': '',
                'eta': '',
                'message': 'Selesai! Mengirim ke browser...'
            }

        return send_file(downloaded_file, as_attachment=True, download_name=download_name, mimetype=mimetype)
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        if job_id:
            DOWNLOAD_PROGRESS[job_id] = {
                'status': 'error',
                'percent': 0,
                'speed': '',
                'eta': '',
                'message': str(e)
            }
        print(f"[IGGrab] Merge error: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    html_path = os.path.realpath('index.html')
    threading.Timer(0.8, lambda: webbrowser.open('file://' + html_path)).start()
    app.run(port=5001, debug=True, use_reloader=False)