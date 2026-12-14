"""Descarga los recursos originales, inspecciona codecs y genera el SMIL."""
from pathlib import Path
import json
import shutil
import subprocess
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path('/work')
BASE = 'https://www.atc.uniovi.es/grado/4is/'

def download(name):
    target = ROOT / 'downloads' / name
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        print('Descargando', name, flush=True)
        temporary = target.with_suffix('.part')
        with urllib.request.urlopen(BASE + name, timeout=120) as response, temporary.open('wb') as output:
            shutil.copyfileobj(response, output)
        temporary.rename(target)
    return target

def extract(name, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(download(name)) as archive:
        for member in archive.infolist():
            if not member.is_dir() and Path(member.filename).suffix.lower() in ('.mp4', '.webm', '.ogv', '.ogg'):
                target = destination / Path(member.filename).name
                if not target.exists():
                    with archive.open(member) as source, target.open('wb') as output:
                        shutil.copyfileobj(source, output)

def probe(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], text=True))

extract('VideosHTML5.zip', ROOT / 'html/video5')
extract('VideosABR.zip', ROOT / 'wowza/content')
(ROOT / 'media').mkdir(exist_ok=True)
shutil.copyfile(download('tv.mp4'), ROOT / 'media/tv.mp4')
shutil.copyfile(ROOT / 'html/video5/big_buck_bunny.mp4', ROOT / 'wowza/content/sample.mp4')
metadata = {}
for path in sorted((ROOT / 'html/video5').glob('*')) + sorted((ROOT / 'wowza/content').glob('*.mp4')) + [ROOT / 'media/tv.mp4']:
    if path.suffix.lower() in ('.mp4', '.webm', '.ogg', '.ogv'):
        metadata[str(path.relative_to(ROOT))] = probe(path)
smil = ET.Element('smil')
ET.SubElement(smil, 'head')
switch = ET.SubElement(ET.SubElement(smil, 'body'), 'switch')
for path in sorted((ROOT / 'wowza/content').glob('conejo*.mp4')):
    streams = metadata[str(path.relative_to(ROOT))]['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next(s for s in streams if s['codec_type'] == 'audio')
    ET.SubElement(switch, 'video', {'src': 'mp4:' + path.name, 'system-bitrate': str(int(video['bit_rate']) + int(audio['bit_rate'])), 'width': str(video['width']), 'height': str(video['height'])})
assert len(switch) >= 2, 'No se encontraron las calidades ABR originales'
ET.indent(smil)
ET.ElementTree(smil).write(ROOT / 'wowza/content/conejo.smil', encoding='utf-8', xml_declaration=True)
(ROOT / 'wowza/content/cam.stream').write_text('udp://0.0.0.0:5004\n')
(ROOT / 'evidencias').mkdir(exist_ok=True)
(ROOT / 'evidencias/ffprobe.json').write_text(json.dumps(metadata, indent=2))
print(json.dumps({p: [{k: s[k] for k in ('codec_type', 'codec_name', 'width', 'height', 'bit_rate') if k in s} for s in v['streams']] for p, v in metadata.items()}, indent=2))
