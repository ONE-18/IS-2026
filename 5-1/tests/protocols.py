"""Prueba los cuatro protocolos y guarda resultados reales, con tiempos limitados."""
from pathlib import Path
import json
import subprocess
import urllib.request

ROOT = Path('/work')
BASE = 'http://wowza:1935'
urls = {
    'HLS': BASE + '/videodemanda/mp4:sample.mp4/playlist.m3u8',
    'DASH': BASE + '/videodemanda/mp4:sample.mp4/manifest.mpd',
    'RTMP': 'rtmp://wowza:1935/videodemanda/mp4:sample.mp4',
    'RTSP': 'rtsp://wowza:1935/videodemanda/mp4:sample.mp4',
    'ABR': BASE + '/abr/smil:conejo.smil/playlist.m3u8',
    'directo': BASE + '/envivo/cam.stream/playlist.m3u8',
}
results = {}
for name, url in urls.items():
    command = ['ffprobe', '-v', 'error', '-rw_timeout', '15000000']
    if name == 'RTSP':
        command += ['-rtsp_transport', 'tcp']
    command += ['-show_entries', 'stream=codec_type,codec_name,width,height,bit_rate', '-of', 'json', url]
    try:
        process = subprocess.run(command, capture_output=True, text=True, timeout=35)
        results[name] = {'returncode': process.returncode, 'stdout': process.stdout, 'stderr': process.stderr}
    except subprocess.TimeoutExpired:
        results[name] = {'error': 'Tiempo límite de 35 segundos'}
    print(name, json.dumps(results[name]), flush=True)
(ROOT / 'evidencias/protocolos.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
assert all(value.get('returncode') == 0 for value in results.values()), 'Hay protocolos no verificados; consultar evidencias/protocolos.json'
