from dataclasses import replace
from pathlib import Path

import pytest

from neuroevolve.research import provenance
from neuroevolve.research.manifest import Manifest, digest, expand


def test_source_identity(tmp_path: Path) -> None:
    a, b = tmp_path / "src", tmp_path / "installed"
    for root, order in ((a, "xy"), (b, "yx")):
        root.mkdir()
        for name in order:
            (root / f"{name}.py").write_bytes(name.encode() + (b"\r\n" if root == a else b"\n"))
    (b / "random.pyc").touch()
    assert provenance.fingerprint(a) == provenance.fingerprint(b)
    (b / "x.py").write_text("changed")
    assert provenance.fingerprint(a) != provenance.fingerprint(b)


def test_no_git_and_compatibility(monkeypatch: pytest.MonkeyPatch) -> None:
    m = expand(Path("experiments/phase5-fixed.toml"))[0]
    key = m.id
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(provenance.platform, "machine", lambda: "other")
    assert provenance.execution()["revision"] is None
    assert m.id == key
    old = m.legacy()
    assert digest(old.record()) == old.id and "source" not in old.record()["software"]
    changed = replace(m, origin=tuple(sorted({**dict(m.origin), "source": "different"}.items())))
    assert changed.id != key
    with pytest.raises(ValueError, match="source"):
        Manifest.restore(changed.record())
    assert Manifest.restore(changed.record(), execute=False) == changed
