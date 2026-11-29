"""Install the hash-pinned upstream Rich source control from standard input."""
import hashlib
import json
import os
import re
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from stealer_agent.demo_samples import RICH_SAMPLE, RICH_SHA256


def install(directory, data):
    if hashlib.sha256(data).hexdigest() != RICH_SHA256:
        raise ValueError("Source differs from Rich 13.4.2")
    install_bytes(directory, RICH_SAMPLE, data)


def install_bytes(directory, name, data):
    target = directory / name
    with NamedTemporaryFile(dir=directory, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        tmp.chmod(0o444)
        try:
            os.link(tmp, target)
        except FileExistsError:
            if target.is_symlink() or target.read_bytes() != data:
                raise ValueError("A different file already occupies the control path")
    finally:
        tmp.unlink()


if __name__ == "__main__":
    config = json.loads(Path("config/vm.json").read_bytes())
    root = Path(config["sample_dir"]).resolve(strict=True)
    if len(sys.argv) == 1:
        install(root, sys.stdin.buffer.read(2101))
    elif len(sys.argv) == 2 and re.fullmatch(r"[0-9a-f]{64}", sys.argv[1]):
        data = sys.stdin.buffer.read(32_000_001)
        if len(data) > 32_000_000 or hashlib.sha256(data).hexdigest() != sys.argv[1]:
            raise ValueError("Release binary hash or size mismatch")
        install_bytes(root, "ref_" + sys.argv[1][:16] + ".bin", data)
    else:
        raise ValueError("Expected a release SHA-256")
