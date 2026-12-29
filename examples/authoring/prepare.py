"""In a fresh exercise directory, pin the reviewed files beside the source."""
from pathlib import Path
import hashlib
import json
import shutil

def pin(filename):
    return dict(path=filename, sha256=hashlib.sha256(Path(filename).read_bytes()).hexdigest())

def prepare():
    here = Path(__file__).resolve().parent
    if any(Path(name).exists() for name in ('variation.lua','source.json')):
        raise FileExistsError("Use a fresh exercise directory")
    shutil.copyfile(here/'variation.lua','variation.lua')
    source = {
        "schema_version": "mantra.model-source/v1alpha1",
        "base": pin("built.json"),
        "modules": [dict(id="variation", version="1.0.0", **pin("variation.lua"))],
        "calls": [{
            "namespace": "VOL", "module": "variation",
            "arguments": {"parameter": "V", "target": "volume", "block": "between",
                          "sd": {"value": 0.2, "unit": "1"}},
            "changes": ["between", "volume"]
        }]
    }
    Path("source.json").write_text(json.dumps(source, indent=2)+"\n")

if __name__ == "__main__":
    prepare()
