"""Audit the catalog independently of the atlas refresh, and check assigned lessons."""
from collections import defaultdict
import csv
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys

import atlas

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT/'reference/coverage.tsv'
LESSONS = ROOT/'reference/lessons.tsv'


def read(name):
    return json.loads((ROOT/name).read_text())


def fingerprint(item):
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]


def chapters():
    return {i['key']:(ROOT/'chapters'/(i['key']+'.qmd')).read_text() for i in read('contents.json')}


def assignments():
    with LESSONS.open() as f:
        return list(csv.reader(f, delimiter='\t'))[1:]


def section(text, anchor):
    lines = text.splitlines()
    starts = [(i,len(line.split()[0])) for i,line in enumerate(lines)
              if line.startswith('#') and line.endswith('{#sec-'+anchor+'}')]
    if len(starts)!=1:
        return ''
    i,level = starts[0]
    end = next((j for j in range(i+1,len(lines))
                if re.match(r'^#{1,'+str(level)+r'}\s',lines[j])),len(lines))
    return '\n'.join(lines[i+1:end])


def audit(texts, lessons):
    errors=[]
    for chapter,anchor,terms in lessons:
        body=section(texts.get(chapter,''),anchor)
        # A link destination or an HTML comment cannot establish an explanation.
        body=re.sub(r'<!--.*?-->|\]\((?!assets/)[^)]*\)',']',body,flags=re.S)
        missing=[t for t in terms.split('|') if t.casefold() not in body.casefold()]
        if not body or missing:
            errors.append(f'{chapter}#sec-{anchor} needs '+(', '.join(missing) or 'a unique heading'))
    return errors


def inventory(data, texts, lessons, optimizers, methods):
    # A literal citation is weaker evidence than a lesson. Do not count generated
    # backlinks, the atlas, downloaded shell scripts or figure instructions as text.
    prose='\n'.join(t for k,t in texts.items() if k!='commands')
    cited=set(re.findall(r'(?<![\w-])mantra ('+'|'.join(map(re.escape,sorted(data['commands'], key=len, reverse=True)))+r')(?![\w-])',prose))
    wrappers=set(re.findall(r'\b(mantra_\w+)\s*\(',prose))
    options=defaultdict(dict)
    yield 'kind\tname\tassignment\tfingerprint'
    for name,cmd in sorted(data['commands'].items()):
        for arg in cmd['arguments']:
            if arg.get('long'):
                options[arg['long']][name]=arg
        evidence='mention' if name in cited or atlas.r_name(name) in wrappers else 'reference'
        try:
            home=list(texts)[atlas.chapter(name)-1]
        except KeyError:
            raise SystemExit(f"Assign mantra {name} to a chapter in scripts/atlas.py")
        yield f'command\t{name}\t{home}/{evidence}\t{fingerprint(cmd)}'
    for group,records in [('option',options),('document',data['documents']),
                          ('optimizer',optimizers),('method',methods)]:
        for name,value in sorted(records.items()):
            yield f'{group}\t{name}\t-\t{fingerprint(value)}'
    for chapter,anchor,terms in sorted(lessons):
        yield f'lesson\t{anchor}\t{chapter}\t{fingerprint(terms)}'


def check():
    texts=chapters()
    lessons=assignments()
    errors=audit(texts,lessons)
    proposed=list(inventory(read('reference/catalog.json'),texts,lessons,
                            read('examples/optimization/registry.json'),
                            read('reference/methods.json')['methods']))
    if sys.argv[1:]==['--propose']:
        print('\n'.join(proposed))
    else:
        delta=list(difflib.unified_diff(LEDGER.read_text().splitlines(),proposed,
                                       'reviewed coverage','candidate coverage',n=0,lineterm=''))
        if delta:
            errors+=delta+['Review the affected lessons before updating reference/coverage.tsv. See CONTRIBUTING.md.']
    if errors:
        raise SystemExit('\n'.join(errors))
    if '--propose' not in sys.argv:
        print(f"Feature coverage checked for {len(atlas.CMD)-1} commands and {len(lessons)} lessons.")


if __name__=='__main__':
    check()
