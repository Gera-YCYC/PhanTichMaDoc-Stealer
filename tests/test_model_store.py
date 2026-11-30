import hashlib
import json

import pytest

from scripts.check_model_store import inspect


def test_native_and_legacy_store_match_the_original_manifest(tmp_path):
    blobs = tmp_path / "blobs"
    blobs.mkdir()

    def blob(media, content):
        digest = hashlib.sha256(content).hexdigest()
        (blobs / ("sha256-" + digest)).write_bytes(content)
        return {"mediaType": media, "digest": "sha256:" + digest, "size": len(content)}

    media = "application/vnd.docker.distribution.manifest.v2+json"
    layer = blob("application/vnd.ollama.image.model", b"123")
    original = {"schemaVersion": 2, "mediaType": media, "config": blob("config", b"{}"), "layers": [layer]}
    data = json.dumps(original).encode()
    descriptor = blob(media, data)
    legacy = tmp_path / "manifests/registry.ollama.ai/library/unit/test"
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps({**original, "layers": [layer, descriptor]}))
    expected = descriptor["digest"][7:]
    assert expected in inspect(tmp_path, "unit:test", verify_blobs=True)["matching_manifest_digests"]
    # An embedded descriptor whose layers no longer match cannot identify the active model.
    alternate = blob("application/vnd.ollama.image.model", b"456")
    legacy.write_text(json.dumps({**original, "layers": [alternate, descriptor]}))
    assert expected not in inspect(tmp_path, "unit:test")["matching_manifest_digests"]
    native = tmp_path / "manifests-v2/ollama.com/library/unit/test"
    native.parent.mkdir(parents=True)
    native.write_bytes(data)
    assert inspect(tmp_path, "unit:test")["matching_manifest_digests"] == [expected]
    (blobs / layer["digest"].replace(":", "-")).write_bytes(b"abc")
    with pytest.raises(ValueError, match="digest mismatch"):
        inspect(tmp_path, "unit:test", verify_blobs=True)
    with pytest.raises(ValueError, match="is missing"):
        inspect(tmp_path, "unit:absent")
