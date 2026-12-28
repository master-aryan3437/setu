from pathlib import Path
import hashlib
import subprocess
import sys

root = Path(__file__).resolve().parent
engine = root / "SETU-Evidence-Engine-V1.0"
for script in ("SETU-E5/fetch.py", "SETU-XLMR/fetch_xlr.py"):
    subprocess.run([sys.executable, str(engine / script)], check=True)
for line in (engine / "sha256.txt").read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    with (engine / name.replace(chr(92), "/")).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {name}")
print("Frozen evidence engine verified")
