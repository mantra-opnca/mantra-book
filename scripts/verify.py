"""Verify local navigation, chapter state, figure assets and PDF edition before deployment."""
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from pathlib import Path
import json, subprocess, re

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.targets=set()
        self.ids=set()
        self.source=path.read_text()
        self.feed(self.source)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        if tag in ('a','link','img','script'):
            self.targets.add(a.get('href',a.get('src','')))

base=Path('.build/html/_book')
pages={p.name:Page(p) for p in base.glob('*.html')}
assert (base/'curves.svg').exists() and (base/'search.json').stat().st_size>1000
for name,page in pages.items():
    for target in page.targets:
        u=urlsplit(target)
        if u.scheme or u.netloc or not target or target=='#':
            continue
        path=Path(unquote(u.path) or name)
        assert not path.is_absolute() and (base/path).exists(),(name,target)
        if u.fragment and path.name in pages:
            assert unquote(u.fragment) in pages[path.name].ids,(name,target)
    assert '/Users/' not in page.source and '/private/tmp/' not in page.source
items=json.loads(Path('contents.json').read_text())
for i,item in enumerate(items):
    name=item['key']+'.html'
    assert name in pages['review.html'].source
    assert '<strong>'+item['stage']+'</strong>' in pages[name].source
    if i<30:
        assert f'data-number="{i+1}.1"' in pages[name].source,name
text=subprocess.check_output(['pdftotext',base/'mantra-book.pdf','-'],text=True)
stamp=re.search(r'Working Draft · [0-9-]+ · [a-z0-9]+',pages['index.html'].source)[0]
assert stamp in text and 'P01' in text and 'MANTRA' in text
for label in ('Awaiting human review','Changed since review','Human reviewed'):
    if label in pages['introduction.html'].source:
        assert label in text and label in pages['review.html'].source
        break
else:
    raise AssertionError('Missing review state')
print('Verified',len(pages),'pages and PDF:',stamp)
