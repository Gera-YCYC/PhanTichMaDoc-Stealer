"""Install the hash-pinned upstream Rich source control from standard input."""
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from stealer_agent.demo_samples import RICH_SAMPLE, RICH_SHA256


def install(directory, data):
    if hashlib.sha256(data).hexdigest() != RICH_SHA256:
        raise ValueError("Source differs from Rich 13.4.2")
    target = directory / RICH_SAMPLE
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
    install(Path(config["sample_dir"]).resolve(strict=True), sys.stdin.buffer.read(2101))
