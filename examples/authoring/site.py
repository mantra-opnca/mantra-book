"""Create a direct execution profile with a staging area on this machine."""
from pathlib import Path
import json
import shutil

binary = shutil.which('mantra')
if not binary:
    raise SystemExit("Put mantra on PATH first")
stage = Path('stage').resolve()
stage.mkdir()
with Path('site.lua').open('x') as f:
    f.write('''api_version = 2
profile = {
  name = "book-local",
  transport = { kind = "local" },
  site = { staging_root = %s, mantra = %s, timeout_seconds = 30 },
  manager = { kind = "direct" }
}
function resources(job)
  return { cpus = job.threads or 1 }
end
''' % (json.dumps(str(stage), ensure_ascii=False),
       json.dumps(str(Path(binary).resolve()), ensure_ascii=False)))
