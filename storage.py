"""Atomic replacement for panel-owned JSON. Never reuse the target as scratch space."""
from contextlib import contextmanager
from pathlib import Path
import json
import tempfile


@contextmanager
def staged_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=path.name + ".",
                                      suffix=".tmp", encoding="utf8", delete=False)
    scratch = Path(tmp.name)
    try:
        with tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
        yield
        scratch.replace(path)
    finally:
        scratch.unlink(missing_ok=True)


def save_json(path, data):
    with staged_json(path, data):
        pass
