"""Collect a second static reading of the signed control, without starting Ollama."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from sync_vm import DEST, ROOT, SSH


WHEELS = {
    "dnfile-0.17.0-py3-none-any.whl": "d477f2b371e87bd66f916e0e68fbfb336fa797b915f3ae1d329c984914b80775",
    "dncil-1.0.2-py3-none-any.whl": "69d389e9b850fa9afa2e37ca252b01476379991eee88fd33ab76f924d36dd68d",
}
GUEST = """PYTHONPATH=/opt/stealer-lab/deps python3 -c '
from tempfile import NamedTemporaryFile
import subprocess, sys
with NamedTemporaryFile(suffix=".pyz") as audit:
    audit.write(sys.stdin.buffer.read())
    audit.flush()
    subprocess.run([sys.executable, audit.name], check=True)
'"""


def read_guest():
    reader = (ROOT / "eval/aspnet_il_reader.py").read_bytes()
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        bundle.writestr("__main__.py", reader)
        for name, digest in WHEELS.items():
            path = ROOT / "private/aspnet-il-wheels" / name
            wheel = path.read_bytes()
            if sha256(wheel).hexdigest() != digest:
                raise ValueError(f"Wheel differs from PyPI release: {name}")
            with ZipFile(BytesIO(wheel)) as package:
                for member in package.namelist():
                    if member.endswith(".py"):
                        bundle.writestr(member, package.read(member))
    output = subprocess.check_output(["ssh", *SSH, DEST, GUEST], input=archive.getvalue(), timeout=60)
    return {**json.loads(output), "wheels": WHEELS, "reader_sha256": sha256(reader).hexdigest()}


if __name__ == "__main__":
    data = read_guest()
    target = ROOT / "private/aspnet-control-evidence.json"
    if target.exists() and json.loads(target.read_bytes()) != data:
        raise ValueError("Existing reading differs. Preserve it for comparison.")
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"{len(data['methods'])} methods · {data['sha256']}")
