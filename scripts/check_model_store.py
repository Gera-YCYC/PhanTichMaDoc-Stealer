"""Inspect the configured Ollama model on disk without starting Ollama or VMware."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def inspect(store, model, *, verify_blobs=False):
    repository, separator, tag = model.rpartition(":")
    if not separator or "/" in tag:
        repository, tag = model, "latest"
    parts = repository.split("/")
    if len(parts) == 1:
        parts.insert(0, "library")
    if "." not in parts[0] and ":" not in parts[0] and parts[0] != "localhost":
        parts.insert(0, "registry.ollama.ai")
    for component in [*parts, tag]:
        if not re.fullmatch(r"[\w.-]+", component) or component in (".", ".."):
            raise ValueError(f"Unsupported local model path component: {component!r}")
    v2_host = "ollama.com" if parts[0] == "registry.ollama.ai" else parts[0]
    manifest = store.joinpath("manifests-v2", v2_host, *parts[1:], tag)
    if not manifest.is_file():
        manifest = store.joinpath("manifests", *parts, tag)
    if not manifest.is_file():
        raise ValueError(f"Model {model} is missing in {store}. Choose its installed store with -ModelDirectory.")
    data = manifest.read_bytes()
    index = json.loads(data)
    if not isinstance(index, dict) or not isinstance(index.get("layers"), list) or not index["layers"]:
        raise ValueError("Missing model layers in Ollama manifest")
    blobs = {}
    for item in [index["config"], *index["layers"]]:
        digest = item["digest"]
        if (not re.fullmatch(r"sha256:[0-9a-f]{64}", digest) or type(item["size"]) is not int
                or item["size"] < 0 or blobs.setdefault(digest, item["size"]) != item["size"]):
            raise ValueError("Invalid Ollama blob descriptor")
    disk_digest = hashlib.sha256(data).hexdigest()
    manifest_digests = [disk_digest]
    for digest, size in blobs.items():
        blob = store / "blobs" / digest.replace(":", "-")
        if not blob.is_file() or blob.stat().st_size != size:
            raise ValueError(f"Missing or incomplete model blob: {digest}")
        if verify_blobs:
            with blob.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest[7:]:
                    raise ValueError(f"Model blob digest mismatch: {digest}")
    for layer in index["layers"]:
        if layer["mediaType"] != "application/vnd.docker.distribution.manifest.v2+json":
            continue
        nested = (store / "blobs" / layer["digest"].replace(":", "-")).read_bytes()
        inner = json.loads(nested)
        if (hashlib.sha256(nested).hexdigest() == layer["digest"][7:]
                and inner.get("config") == index["config"]
                and inner.get("layers") == [row for row in index["layers"] if row != layer]):
            manifest_digests.append(layer["digest"][7:])
    return {"model": model, "manifest_sha256": disk_digest, "matching_manifest_digests": manifest_digests,
            "blobs": len(blobs), "bytes": sum(blobs.values()), "blob_hashes_verified": verify_blobs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--verify-blobs", action="store_true")
    args = parser.parse_args()
    try:
        model = json.loads(args.config.read_text(encoding="utf-8-sig"))["model"]
        print(json.dumps(inspect(args.store.resolve(), model, verify_blobs=args.verify_blobs)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"{exc}\n")
