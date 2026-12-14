"""Hace persistente la recepción UDP y conserva la configuración existente."""
from pathlib import Path
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[1]
for name in ('videodemanda', 'abr', 'envivo'):
    path = root / 'wowza/conf' / name / 'Application.xml'
    text = path.read_text()
    text = text.replace('<Name>vod</Name>', f'<Name>{name}</Name>').replace('<Name>live</Name>', f'<Name>{name}</Name>')
    path.write_text(text)
path = root / 'wowza/conf/StartupStreams.xml'
tree = ET.parse(path)
streams = tree.getroot().find('StartupStreams')
if not any(s.findtext('Application') == 'envivo/_definst_' and s.findtext('StreamName') == 'cam.stream' for s in streams):
    stream = ET.SubElement(streams, 'StartupStream')
    ET.SubElement(stream, 'Application').text = 'envivo/_definst_'
    ET.SubElement(stream, 'MediaCasterType').text = 'rtp'
    ET.SubElement(stream, 'StreamName').text = 'cam.stream'
ET.indent(tree)
tree.write(path, encoding='utf-8', xml_declaration=True)
print('Aplicaciones y recepción UDP configuradas de forma persistente.')
