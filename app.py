import os
import sys
import json
import re
import time
import uuid
import threading
import subprocess
import hashlib
import urllib.parse
from flask import Flask, request, jsonify, render_template, send_from_directory, url_for, Response
from flask_cors import CORS

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['DOWNLOAD_FOLDER'] = os.path.join(BASE_DIR, 'downloads')

YTDLP_CMD = [sys.executable, '-m', 'yt_dlp']

CORS(app)

QUALITY_TIERS = [2160, 1440, 1080, 720, 480, 360]

downloads = {}
downloads_lock = threading.Lock()

progress_line_re = re.compile(
    r'\[download\]\s+([\d.]+)%\s+of\s+~?\s*([\d.]+\s*[KMG]?i?B)?\s+at\s+(.+?)\s+ETA\s+([\d:]+)'
)
merger_re = re.compile(r'\[Merger\]')
final_re = re.compile(r'\[download\]\s+100%')


def parse_filesize(text):
    if not text:
        return 0
    text = text.strip()
    multipliers = {'B': 1, 'KiB': 1024, 'MiB': 1024**2, 'GiB': 1024**3, 'KB': 1000, 'MB': 1000**2, 'GB': 1000**3}
    for suffix, mult in multipliers.items():
        if text.endswith(suffix):
            try:
                return float(text[:-len(suffix)].strip()) * mult
            except ValueError:
                return 0
    try:
        return float(text)
    except ValueError:
        return 0


def parse_speed(text):
    text = text.strip().lower()
    if text == 'unknown speed' or text == 'unknown':
        return 0
    multipliers = {'b/s': 1, 'kib/s': 1024, 'mib/s': 1024**2, 'gib/s': 1024**3, 'kb/s': 1000, 'mb/s': 1000**2, 'gb/s': 1000**3}
    for suffix, mult in multipliers.items():
        if text.endswith(suffix):
            try:
                return float(text[:-len(suffix)].strip()) * mult
            except ValueError:
                return 0
    # Try raw bytes/s
    try:
        return float(text)
    except ValueError:
        return 0


def sanitize_filename(name):
    return re.sub(r'[<>:"/\\|?*]', '_', name)[:100]


def classify_format(f):
    vcodec = f.get('vcodec', 'none')
    acodec = f.get('acodec', 'none')
    if vcodec == 'none' and acodec != 'none':
        return 'audio'
    if acodec == 'none' and vcodec != 'none':
        return 'video'
    if vcodec != 'none' and acodec != 'none':
        return 'combined'
    return 'skip'


def build_quality_tiers(info):
    formats = info.get('formats', [])

    video_formats = []
    audio_formats = []
    combined_formats = []

    for f in formats:
        ftype = classify_format(f)
        if ftype == 'skip':
            continue
        entry = {
            'format_id': f['format_id'],
            'ext': f.get('ext', 'mp4'),
            'height': f.get('height') or 0,
            'filesize': f.get('filesize') or f.get('filesize_approx') or 0,
            'tbr': f.get('tbr') or 0,
            'fps': f.get('fps') or 0,
            'format_note': f.get('format_note', ''),
            'vcodec': f.get('vcodec', ''),
            'acodec': f.get('acodec', ''),
        }
        if ftype == 'video':
            video_formats.append(entry)
        elif ftype == 'audio':
            audio_formats.append(entry)
        else:
            combined_formats.append(entry)

    video_formats.sort(key=lambda x: (-x['height'], -x['tbr']))
    audio_formats.sort(key=lambda x: -x['tbr'])
    combined_formats.sort(key=lambda x: (-x['height'], -x['tbr']))

    best_audio = audio_formats[0] if audio_formats else None
    best_audio_size = best_audio['filesize'] if best_audio else 0

    tiers = []
    seen_heights = set()

    for tier_h in QUALITY_TIERS:
        best_video = None
        best_combined = None

        for v in video_formats:
            if v['height'] <= tier_h + 50:
                if best_video is None or v['height'] > best_video['height']:
                    best_video = v

        for c in combined_formats:
            if c['height'] <= tier_h + 50:
                if best_combined is None or c['height'] > best_combined['height']:
                    best_combined = c

        if not best_video and not best_combined:
            continue

        actual_h = 0
        ext = 'mp4'
        filesize = 0
        fps = 0

        if best_combined and (not best_video or best_combined['height'] >= best_video['height']):
            actual_h = best_combined['height']
            ext = best_combined['ext']
            filesize = best_combined['filesize']
            fps = best_combined['fps']
            format_spec = f'best[height<={tier_h}]'
            label_h = best_combined['height']
        elif best_video:
            actual_h = best_video['height']
            ext = best_video['ext']
            filesize = (best_video['filesize'] or 0) + (best_audio_size or 0)
            fps = best_video['fps']
            format_spec = f'bestvideo[height<={tier_h}]+bestaudio/best[height<={tier_h}]'
            label_h = best_video['height']
        else:
            continue

        seen_heights.add(actual_h)
        label = f'{label_h}p'

        tiers.append({
            'label': label,
            'height': label_h,
            'ext': ext,
            'filesize': filesize,
            'fps': fps,
            'format_spec': format_spec,
            'tbr': best_video['tbr'] if best_video else (best_combined['tbr'] if best_combined else 0),
        })

    audio_tiers = []
    if best_audio:
        audio_tiers.append({
            'label': 'Audio Only',
            'height': 0,
            'ext': best_audio['ext'],
            'filesize': best_audio['filesize'],
            'fps': 0,
            'format_spec': 'bestaudio/best',
            'tbr': best_audio['tbr'],
        })

    return {'quality_tiers': tiers, 'audio_tiers': audio_tiers}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/info', methods=['POST'])
def get_info():
    data = request.get_json()
    url = data.get('url')
    if not url:
        return jsonify({'error': 'URL is required'}), 400

    try:
        result = subprocess.run(
            YTDLP_CMD + ['--dump-json', url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return jsonify({'error': result.stderr.strip()}), 400

        info = json.loads(result.stdout.strip())
        tiers = build_quality_tiers(info)

        return jsonify({
            'title': info.get('title', 'Unknown'),
            'thumbnail': info.get('thumbnail', ''),
            'duration': info.get('duration', 0),
            'extractor': info.get('extractor', ''),
            'extractor_key': info.get('extractor_key', ''),
            'webpage_url': info.get('webpage_url', url),
            **tiers
        })

    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Request timed out'}), 408
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def download_worker(download_id, url, format_spec):
    with downloads_lock:
        progress = downloads.get(download_id, {}).get('progress', {})
        progress['status'] = 'starting'
        progress['percent'] = 0
        progress['speed'] = 0
        progress['speed_display'] = '0 B/s'
        progress['eta'] = '--:--'
        progress['filesize'] = 0
        progress['downloaded'] = 0
        progress['phase'] = 'Preparing...'

    try:
        info_result = subprocess.run(
            YTDLP_CMD + ['--dump-json', url],
            capture_output=True, text=True, timeout=30
        )
        if info_result.returncode != 0:
            with downloads_lock:
                d = downloads.get(download_id)
                if d:
                    d['progress']['status'] = 'error'
                    d['progress']['error'] = info_result.stderr.strip()
            return

        info = json.loads(info_result.stdout.strip())
        title = info.get('title', 'video')
        slug = sanitize_filename(title)
        hash_suffix = hashlib.md5(f'{url}{format_spec}{download_id}'.encode()).hexdigest()[:8]
        output_template = os.path.join(
            app.config['DOWNLOAD_FOLDER'],
            f'{slug} [{hash_suffix}].%(ext)s'
        )

        with downloads_lock:
            d = downloads.get(download_id)
            if d:
                d['slug'] = slug
                d['hash_suffix'] = hash_suffix
                d['output_template'] = output_template
                d['progress']['phase'] = 'Downloading...'

        process = subprocess.Popen(
            YTDLP_CMD + [
                '-f', format_spec,
                '-o', output_template,
                '--no-playlist',
                '--merge-output-format', 'mp4',
                '--embed-thumbnail',
                '--embed-metadata',
                '--newline',
                '--no-colors',
                url
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        with downloads_lock:
            d = downloads.get(download_id)
            if d:
                d['process'] = process

        stderr_lines = []

        for line in process.stdout:
            if downloads_lock.acquire(blocking=False):
                d = downloads.get(download_id)
                if d and d.get('cancel_requested'):
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except:
                        process.kill()
                    d['progress']['status'] = 'cancelled'
                    d['progress']['phase'] = 'Cancelled'
                    downloads_lock.release()
                    return
                downloads_lock.release()

            if merger_re.search(line):
                with downloads_lock:
                    d = downloads.get(download_id)
                    if d:
                        d['progress']['phase'] = 'Merging audio & video...'

            m = progress_line_re.search(line)
            if m:
                percent = float(m.group(1))
                size_text = m.group(2)
                speed_text = m.group(3)
                eta_text = m.group(4)

                speed_bps = parse_speed(speed_text)
                filesize_bytes = parse_filesize(size_text)

                with downloads_lock:
                    d = downloads.get(download_id)
                    if d:
                        d['progress']['percent'] = round(percent, 1)
                        d['progress']['speed'] = speed_bps
                        d['progress']['speed_display'] = speed_text.strip()
                        d['progress']['eta'] = eta_text
                        d['progress']['filesize'] = filesize_bytes
                        d['progress']['downloaded'] = int(filesize_bytes * percent / 100) if filesize_bytes else 0
                        if percent > 0 and not d.get('cancel_requested'):
                            d['progress']['status'] = 'downloading'

        for line in process.stderr:
            stderr_lines.append(line)

        process.wait()

        with downloads_lock:
            d = downloads.get(download_id)
            if not d:
                return
            if d['progress'].get('status') == 'cancelled':
                return
            if process.returncode == 0:
                d['progress']['status'] = 'completed'
                d['progress']['percent'] = 100
                d['progress']['phase'] = 'Complete'

                slug = d.get('slug', '')
                hash_suffix = d.get('hash_suffix', '')

                actual_filename = None
                for f in os.listdir(app.config['DOWNLOAD_FOLDER']):
                    if hash_suffix and hash_suffix in f:
                        actual_filename = f
                        break
                if not actual_filename:
                    for f in os.listdir(app.config['DOWNLOAD_FOLDER']):
                        if slug and f.startswith(slug):
                            actual_filename = f
                            break

                if actual_filename:
                    d['filename'] = actual_filename
                    d['file_url'] = f'http://localhost:5000/downloads/{urllib.parse.quote(actual_filename)}'
                else:
                    d['progress']['error'] = 'Could not locate downloaded file'
                    d['progress']['status'] = 'error'
            else:
                stderr_text = ''.join(stderr_lines).strip() if stderr_lines else ''
                d['progress']['error'] = f'yt-dlp exited with code {process.returncode}: {stderr_text[:500]}'

    except Exception as e:
        with downloads_lock:
            d = downloads.get(download_id)
            if d:
                d['progress']['status'] = 'error'
                d['progress']['error'] = str(e)


@app.route('/api/download', methods=['POST'])
def start_download():
    data = request.get_json()
    url = data.get('url')
    format_spec = data.get('format_spec')

    if not url or not format_spec:
        return jsonify({'error': 'URL and format_spec are required'}), 400

    download_id = uuid.uuid4().hex[:12]

    with downloads_lock:
        downloads[download_id] = {
            'process': None,
            'cancel_requested': False,
            'slug': '',
            'hash_suffix': '',
            'output_template': '',
            'filename': None,
            'file_url': None,
            'progress': {
                'status': 'queued',
                'percent': 0,
                'speed': 0,
                'speed_display': '0 B/s',
                'eta': '--:--',
                'filesize': 0,
                'downloaded': 0,
                'phase': 'Queued...',
            }
        }

    thread = threading.Thread(
        target=download_worker,
        args=(download_id, url, format_spec),
        daemon=True
    )
    thread.start()

    return jsonify({'download_id': download_id})


@app.route('/api/progress/<download_id>')
def get_progress(download_id):
    with downloads_lock:
        d = downloads.get(download_id)
        if not d:
            return jsonify({'status': 'not_found'})

        resp = dict(d['progress'])
        resp['filename'] = d.get('filename')
        resp['file_url'] = d.get('file_url')

        # Clean up completed downloads after 60s
        if resp.get('status') in ('completed', 'error', 'cancelled'):
            def cleanup():
                time.sleep(60)
                with downloads_lock:
                    downloads.pop(download_id, None)
            threading.Thread(target=cleanup, daemon=True).start()

        return jsonify(resp)


@app.route('/api/cancel/<download_id>', methods=['POST'])
def cancel_download(download_id):
    with downloads_lock:
        d = downloads.get(download_id)
        if not d:
            return jsonify({'status': 'not_found'})
        if d.get('process'):
            d['cancel_requested'] = True
            d['process'].terminate()
            d['progress']['status'] = 'cancelled'
            d['progress']['phase'] = 'Cancelled'
        elif d['progress'].get('status') in ('queued', 'starting'):
            d['progress']['status'] = 'cancelled'
            d['progress']['phase'] = 'Cancelled'
        else:
            return jsonify({'status': 'already_done', 'current_status': d['progress'].get('status')})

    return jsonify({'status': 'cancelled'})


@app.route('/downloads/<filename>')
def serve_file(filename):
    return send_from_directory(app.config['DOWNLOAD_FOLDER'], filename, as_attachment=True)


if __name__ == '__main__':
    os.makedirs(app.config['DOWNLOAD_FOLDER'], exist_ok=True)
    app.run(debug=False, host='0.0.0.0', port=5000)
