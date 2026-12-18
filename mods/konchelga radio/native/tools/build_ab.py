"""Round 13: offline A/B only. Never installs anything."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
repo = here.parents[3]
review = here.parents[1] / 'external-native-radio'
base = review / 'round4/resources/music_common-base.dat86.rel'
stock = review / 'round4/resources/sounds_common-base.dat166.rel'
sounds = review / 'round10/resources/sounds_common.dat166.rel'
output = repo / 'work/konchelga-ab13'

def check(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f'Unexpected SHA-256: {path}')

check(sounds, '71a940cad34d79e9605d36dad7fa42723ca1c8c771c5cecf6c6ef663440fa6ad')
cfg = json.loads((here.parent / 'konchelga.json').read_text(encoding='utf8'))
for t in cfg['tracks']:
    t['awc'] = str(review / 'round12/audio/poshlaya-molly/awc' / Path(t['awc']).name)
output.mkdir(parents=True, exist_ok=False)
for variant in ['A','B']:
    cfg['playlist_sound_set'] = variant == 'B'
    manifest = output / (variant + '.json')
    manifest.write_text(json.dumps(cfg, indent=2), encoding='utf8')
    subprocess.run([sys.executable, here/'native_author.py', 'build', '--manifest', manifest,
        '--music', base, '--music-sha256', '2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08',
        '--sounds', stock, '--sounds-from', sounds, '--sounds-layout', 'v09',
        '--out', output/variant], check=True)
    if variant == 'A':
        check(output/'A/config/music_common.dat86.rel','ea3a75dca3ce19ffb2aaecfd2427ca44daf46ebba085524597821387a8976a14')
    else:
        check(output/'B/config/music_common.dat86.rel','9c88d10750bf0ff81a1d89e4773c70b61cb4951d89c83a9b5614fd9009a03497')
