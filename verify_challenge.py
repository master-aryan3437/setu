"""Check a clean SETU challenge checkout without loading models or using the network."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest = json.loads((root / 'challenge-sha256.json').read_text('utf8'))
bad = []
for name, expected in manifest['files'].items():
    path = root / name
    if not path.is_file():
        bad.append(name)
        continue
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            bad.append(name)
if bad:
    raise SystemExit('Missing or changed files: ' + ', '.join(bad))
print(manifest['tag'], len(manifest['files']), 'files verified')
