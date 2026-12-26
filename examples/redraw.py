"""Rebuild one book SVG without altering the source checkout. Run from the book root."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RECORDS = json.loads((ROOT/'examples/figures.json').read_text())


def redraw(name, destination):
    if destination.exists():
        raise SystemExit(f'Choose a new destination. {destination} exists.')
    asset = Path('assets',name+'.svg')
    source = RECORDS[name]['source']
    with TemporaryDirectory() as directory:
        work = Path(directory)
        for folder in ('examples','chapters','scripts','assets'):
            shutil.copytree(ROOT/folder,work/folder,ignore=shutil.ignore_patterns('__pycache__','run','*.ndjson'))
        shutil.copy(ROOT/'contents.json',work)
        (work/asset).unlink()
        if name=='oral':
            sys.path.insert(0,str(ROOT/'scripts'))
            from figure import plot
            (work/asset).write_text(plot(work/'examples/oral'))
        elif name=='project-vpc':
            # restore.py verifies all graphical marks against the published export.
            shutil.copy(ROOT/asset,work/asset)
            for program in ('workflow/check.py','comparisons/restore.py'):
                subprocess.run([sys.executable,'examples/'+program,'lesson'],cwd=work,check=True)
            shutil.copy(work/'lesson/vpc.svg',destination)
            return
        else:
            subprocess.run([sys.executable,source,'--write'],cwd=work,check=True)
        if (work/asset).read_bytes()!=(ROOT/asset).read_bytes():
            raise SystemExit(f'Figure differs from {asset}. Check the inputs and generator.')
        shutil.copy(work/asset,destination)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('figure',choices=sorted(RECORDS))
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    redraw(args.figure,args.output.resolve())
