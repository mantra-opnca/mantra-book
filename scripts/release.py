"""Resolve the book's public release pin, independently of developer checkouts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = json.loads((ROOT/'reference/release.json').read_text())
TAG = PIN['tag']
REPO = 'mantra-opnca/mantra'
CACHE = Path(os.environ.get('MANTRA_BOOK_CACHE', Path.home()/'.cache/mantra-book'))/TAG
PARTS = ('agents', 'adapters/pharmpy', 'bindings/r')
SUFFIX = '.exe' if sys.platform=='win32' else ''


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def asset(name):
    machine=platform.machine().lower()
    arch={'arm64':'arm64','aarch64':'arm64','amd64':'x64','x86_64':'x64'}[machine]
    return f'{name}-{sys.platform}-{arch}{SUFFIX}'


def checksum(path, name):
    with path.open('rb') as stream:
        value=hashlib.file_digest(stream,'sha256').hexdigest()
    require(value==PIN['sha256'][asset(name)], f'{path} does not match {TAG} {asset(name)}')


def check_record():
    oral=json.loads((ROOT/'examples/oral/results.json').read_text())
    require(oral['sha256']==PIN['sha256']['mantra-darwin-arm64'] and
            oral['version']=='mantra '+TAG.removeprefix('v'),'Check the oral fit with the pinned release')
    for name in ('README.md','chapters/introduction.qmd','chapters/model-library.qmd'):
        text=(ROOT/name).read_text()
        require(TAG in text and ('model-library' in name or PIN['doi'] in text),
                f'Reconcile {name} with the release pin')


def check_source(source):
    check_record()
    require(source.is_dir(), 'Run python3 scripts/release.py install to prepare '+TAG)
    for path in ('',*PARTS):
        repo=source/path
        expected=output('git','-C',source,'rev-parse','HEAD:'+path) if path else PIN['commit']
        require(output('git','-C',repo,'rev-parse','HEAD')==expected, f'Wrong release source at {repo}')
        require(not output('git','-C',repo,'status','--porcelain','--ignore-submodules=all'),
                f'Use a clean release checkout at {repo}')


def install():
    CACHE.mkdir(parents=True,exist_ok=True)
    source=CACHE/'source'
    if not source.exists():
        subprocess.run(['git','clone','--depth=1','--branch',TAG,'https://github.com/'+REPO+'.git',source],check=True)
    require(output('git','-C',source,'rev-parse','HEAD')==PIN['commit'],'Unexpected tag target')
    subprocess.run(['git','-C',source,'submodule','update','--init','--',*PARTS],check=True)
    check_source(source)
    folder=CACHE/'bin'
    folder.mkdir(exist_ok=True)
    for name in ('mantra','mantra-ui'):
        target=folder/(name+SUFFIX)
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                subprocess.run(['gh','release','download',TAG,'--repo',REPO,'--dir',tmp,'--pattern',asset(name)],check=True)
                download=Path(tmp)/asset(name)
                checksum(download,name)
                download.chmod(0o755)
                download.replace(target)
        checksum(target,name)


def activate():
    source=Path(os.environ.get('MANTRA_SOURCE',CACHE/'source')).resolve()
    binary=Path(os.environ.get('MANTRA_BIN',CACHE/'bin'/('mantra'+SUFFIX))).resolve()
    check_source(source)
    os.environ.update(MANTRA_SOURCE=str(source),MANTRA_BIN=str(binary),
                      PATH=str(binary.parent)+os.pathsep+os.environ['PATH'])
    for name in ('mantra','mantra-ui'):
        exe=binary.parent/(name+SUFFIX)
        require(exe.is_file() and shutil.which(name) and Path(shutil.which(name)).resolve()==exe,
                f'Expected {name} at {exe}')
        checksum(exe,name)
        require(output(exe,'--version')==name+' '+TAG.removeprefix('v'),'Unexpected executable version')
    require(binary.name=='mantra'+SUFFIX,'MANTRA_BIN must select the verified CLI')
    print('Verified',TAG,PIN['commit'],asset('mantra'),asset('mantra-ui'),flush=True)
    return source


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['install','latest','verify','run'])
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if args.action=='latest':
        live=output('gh','release','view','--repo',REPO,'--json','tagName','--jq','.tagName')
        require(live==TAG,f'MANTRA {live} is available. Review reference/release.json and regenerate the book from the published release.')
    else:
        if args.action=='install':
            install()
        activate()
        if args.action=='run':
            require(args.command,'Supply the command to run under the release environment')
            os.execvp(args.command[0],args.command)
