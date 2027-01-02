"""Verify local navigation, chapter state, figure assets and PDF edition before deployment."""
from html.parser import HTMLParser
from html import unescape
from urllib.parse import urlsplit, unquote
from pathlib import Path
import json, subprocess, re

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.targets=set()
        self.enlargements=set()
        self.images={}
        self.ids=set()
        self.source=path.read_text()
        self.feed(self.source)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='img' and 'src' in a:
            self.images[a['src']]=a.get('alt','')
        if tag=='a' and 'lightbox' in a.get('class','').split():
            self.enlargements.add(a.get('href'))
        if 'id' in a:
            self.ids.add(a['id'])
        if tag in ('a','link','img','script'):
            self.targets.add(a.get('href',a.get('src','')))

base=Path('.build/html/_book')
pages={p.name:Page(p) for p in base.glob('*.html')}
assert (base/'curves.svg').read_bytes()==Path('assets/curves.svg').read_bytes()
assert (base/'search.json').stat().st_size>1000
notice='MANTRA is a research tool and has not been validated for clinical, diagnostic, or regulatory use.'
for name,page in pages.items():
    assert page.source.count(notice)==1,name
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
    if item['part']!='Appendices':
        assert f'data-number="{i+1}.1"' in pages[name].source,name
text=subprocess.check_output(['pdftotext',base/'mantra-book.pdf','-'],text=True)
assert notice in ' '.join(re.sub(r'-\s*\n','',text).split()),'PDF preface'
stamp=re.search(r'Working Draft · [0-9-]+ · [a-z0-9]+',pages['index.html'].source)[0]
assert stamp in text and 'P01' in text and 'MANTRA' in text
pdf_links=set(row.split()[-1] for row in subprocess.check_output(
    ['pdfinfo','-url',base/'mantra-book.pdf'], text=True).splitlines() if '#recipe-' in row)
for number,entry in enumerate(json.loads(Path('epigraphs.json').read_text()),1):
    opener=pages[f'part-{number}.html']
    assert entry['url'] in opener.targets and 'class="epigraph"' in opener.source
    assert entry['author'] in opener.source and entry['author'] in text
    assert ' '.join(entry['quote'].replace('*','').split()) in ' '.join(text.split())
labels=('Awaiting human review','Changed since review','Human reviewed')
for label in labels:
    labeled=[item for item in items if label in pages[item['key']+'.html'].source]
    assert pages['review.html'].source.count(label)==len(labeled),label
    assert text.count(label)==sum(item['stage']!='Outline' for item in labeled),label
for label in ('Example arithmetic checked','Example reproduced with','Example changed, rerun pending'):
    count = sum(label in pages[item['key']+'.html'].source for item in items if item['stage']!='Outline')
    assert text.count(label)==count,(label,count)
for item in items:
    page=pages[item['key']+'.html'].source
    assert sum(label in page for label in labels)==1,item['key']
    for asset in item.get('evidence',[]):
        if asset.startswith('assets/'):
            target=Path(asset).name if asset in ('assets/atlas.js','assets/tide.css','assets/plot-gallery.js') else asset
            assert (base/target).read_bytes()==Path(asset).read_bytes(),asset
    rendered=pages[item['key']+'.html']
    chapter=Path('chapters',item['key']+'.qmd').read_text()
    for asset in re.findall(r'^!\[.*?\]\((assets/[^)]+\.svg)\)',chapter,re.M):
        figure=Path(asset).stem
        assert f"https://book.mantra.tools/{item['key']}.html#recipe-{figure}" in pdf_links,asset
        assert 'recipe-'+figure in rendered.ids, (asset,'missing reproduction instructions')
        assert f'python3 examples/redraw.py {figure} copy.svg' in unescape(re.sub('<[^>]+>', '',rendered.source)),asset
        assert asset in rendered.enlargements, (asset,'figure cannot be enlarged')
        assert rendered.images.get(asset,'').strip(), (asset,'missing alternative text')
from atlas import CMD, DOC, ROOT, anchor, option
atlas=pages['commands.html']
search=json.loads((base/'search.json').read_text())
entries={row['href']:row for row in search}
for item in items:
    chapter=Path('chapters',item['key']+'.qmd').read_text()
    for n,key in re.findall(r'\[[Cc]hapter (\d+)\]\(https://book\.mantra\.tools/([\w-]+)\.html',chapter):
        assert items[int(n)-1]['key']==key,(item['key'],n,key)
language='model-language.html'
for name in CMD:
    if name.startswith('dsl '):
        assert 'commands.html#'+anchor(name) in pages[language].targets,name
for section in pages[language].ids:
    if section.startswith('sec-language-'):
        assert language+'#'+section in entries,section
assert any(href.startswith(language+'#sec-language-') for href in atlas.targets)

for href in entries:
    u=urlsplit(href)
    if u.path in ('commands.html','artifacts.html') and u.fragment:
        assert unquote(u.fragment) in pages[u.path].ids,href
# Verify attribution in both formats, including the actual method anchors returned by search.
import method_sources
sources=method_sources.load()
pdf_targets={unquote(row.split()[-1]) for row in subprocess.check_output(
    ['pdfinfo','-url',base/'mantra-book.pdf'],text=True).splitlines() if 'Annotation' in row}
import model_library, library_page, construction, studies
from zipfile import ZipFile
for name,v in studies.check().items():
    assert 'study-'+v['slug'] in pages['model-library.html'].ids
    with ZipFile(base/'library'/(name+'.zip')) as kit:
        assert set(kit.namelist())==set(v['files'])|{'LICENSE','NOTICE'}
        for file in v['files']:
            assert kit.read(file)==(studies.DIR/name/file).read_bytes()

library=model_library.load()
library_html=pages['model-library.html']
for slug,entry in library['entries'].items():
    fragment=library_page.tag(entry)
    url='model-library.html#'+fragment
    assert fragment in library_html.ids and slug in entries[url]['text'],slug
    assert 'run-'+slug in library_html.ids
    assert library_html.source.count(library_page.study_panel(slug))==1,slug
    assert library_page.BOOK+'#study-'+slug in pdf_targets,slug
    if library_page.studies_for(slug):
        assert 'mantra dsl fit' in entries[url]['text'],slug
    assert 'dsl-'+slug in library_html.ids and library_page.BOOK+'#dsl-'+slug in pdf_targets,slug
    assert library_html.source.count(library_page.dsl_panel(entry))==1,slug
    for record in entry['dsl'].values():
        if 'file' in record:
            src='library/'+record['file']
            assert src in library_html.targets and model_library.digest(base/src)==record['sha256'],src
            assert record['file'] in entries[url]['text'],src
    for prefix in ('view-','errors-'):
        assert prefix+slug in library_html.ids and library_page.BOOK+'#'+prefix+slug in pdf_targets,slug
    for ext in ('json','svg'):
        artifact='library/'+slug+'.map.'+ext
        assert artifact in library_html.targets
        if ext=='json':
            assert json.loads((base/artifact).read_text())==entry['view']['map']
        else:
            assert model_library.digest(base/artifact)==entry['view']['svg']
    assert library_html.source.count(library_page.endpoint_laws.endpoint_panel(entry))==1,slug
    assert library_html.source.count(library_page.model_views.panel(entry,library_page.listing))==1,slug
    table_anchor='parameters-'+slug
    assert table_anchor in library_html.ids and library_page.BOOK+'#'+table_anchor in pdf_targets,slug
    assert library_html.source.count(library_page.params(entry))==1,slug
    assert ROOT+url in pdf_targets and library_page.BOOK+'#run-'+slug in pdf_targets,slug
    assert 'build-'+slug in library_html.ids and library_page.BOOK+'#build-'+slug in pdf_targets,slug
    build='library/'+slug+'.build.sh'
    assert build in library_html.targets and (base/build).read_text()==construction.script(entry),slug
    script='library/'+slug+'.sh'
    assert script in library_html.targets
    assert (base/script).read_text()==model_library.recipe(entry),slug
    for workflow in library_page.figures(entry):
        image='library/'+library_page.art(entry,workflow)
        assert library_html.images[image]==workflow['image']['alt'] and library_html.images[image]
        assert ROOT+image in pdf_targets and model_library.digest(base/image)==workflow['image']['sha256']
index=pages['notation.html']
for key,meta in sources['methods'].items():
    fragment='method-'+key
    link='notation.html#'+fragment
    assert fragment in index.ids and link in atlas.targets,key
    assert entries[link]['text']==method_sources.search_text(sources,meta),key
    for work in meta['credits']:
        url=sources['works'][work]['url']
        assert url in index.targets and unquote(url) in pdf_targets,work
for item in items:
    chapter=Path('chapters',item['key']+'.qmd').read_text()
    for url in re.findall(r'\]\((https://doi\.org/[^)]+)\)',chapter):
        assert url in pages[item['key']+'.html'].targets and unquote(url) in pdf_targets,url
# The text available to the copy button must match the published source exactly.
from atlas import COMMAND
import recipes, plot_gallery
for item in items:
    key=item['key']
    original=plot_gallery.expand(key,recipes.chapter(key),True)
    if key==model_library.KEY:
        original=library_page.worked_iv(original,library)
    expected=re.findall(r'~~~(?:sh|bash)\n(.*?)\n~~~',original,re.S)
    listings=re.findall(r'<code class="sourceCode bash">(.*?)</code>',pages[key+'.html'].source,re.S)
    assert [unescape(re.sub('<[^>]+>','',block)) for block in listings]==expected,key
    for raw,listing in zip(expected,listings):
        names=re.findall(r'^\s*mantra ('+COMMAND.pattern+r')',raw,re.M)
        actual=re.findall(r'class="atlas-token" href="commands.html#([^"]+)"><span class="ex">mantra',listing)
        assert actual==[anchor(n) for n in names],(key,names,actual)
for key,option_id in [('nonparametric','cmd-fit--support-request'),
                      ('execution','cmd-fit--max-iterations'),('commands','cmd-simulate--fit')]:
    assert f'class="atlas-token" href="commands.html#{option_id}"' in pages[key+'.html'].source
from catalog import has_r, r_name
for name,c in CMD.items():
    if has_r(name,c):
        assert 'commands.html#r-'+r_name(name) in entries,name
    key=anchor(name)
    assert key in atlas.ids and 'commands.html#'+key in entries,key
    for arg in c['arguments']:
        assert option(name,arg) in atlas.ids,(name,arg['id'])
        if arg.get('long'):
            assert 'commands.html#'+option(name,arg) in entries,(name,arg['id'])
            assert '--'+arg['long'] in entries['commands.html#'+key]['text'],name
assert 'nonparametric.html#sec-nonparametric-2' in atlas.targets
assert 'interchange.html#sec-interchange-2' in atlas.targets
from atlas import FIELDS, EXAMPLES
from artifact_fields import field_id
artifact_page=pages['artifacts.html']
assert {'artifact-route','artifact-topic','artifact-empty'}<=artifact_page.ids
assert (base/'atlas.js').read_bytes()==Path('assets/atlas.js').read_bytes()
field_anchors=set()
for name in DOC:
    groups=FIELDS[name]['groups']
    for group,rows in groups.items():
        for row in rows:
            anchor_id=field_id(name,row['path'],group if len(groups)>1 else '')
            assert anchor_id not in field_anchors and anchor_id in artifact_page.ids,anchor_id
            field_anchors.add(anchor_id)
            if row['path']!='/*':
                assert row['path'] in entries['artifacts.html#doc-'+name]['text'],(name,row['path'])
    if name in EXAMPLES:
        assert 'https://github.com/mantra-opnca/mantra-book/blob/main/'+EXAMPLES[name][0] in artifact_page.targets
    assert ROOT+'artifacts.html#doc-'+name in pdf_targets,name
    assert 'doc-'+name in pages['artifacts.html'].ids
    assert 'artifacts.html#doc-'+name in entries
for item in (x for x in items if x["part"]!="Appendices"):
    assert any('commands.html#cmd-' in t for t in pages[item['key']+'.html'].targets),item['key']
for item in (x for x in items if x["part"]=="Appendices"):
    assert any(row['href'].split('#')[0]==item['key']+'.html' for row in search)
gallery=pages['plot-gallery.html']
lesson=pages['plotting.html']
from zipfile import ZipFile
with ZipFile(base/'plots/custom.zip') as kit:
    assert set(kit.namelist())==set(plot_gallery.KIT)
    for name in plot_gallery.KIT:
        assert kit.read(name)==(plot_gallery.DIRECTORY/name).read_bytes()
assert 'sec-custom-plot' in lesson.ids and ROOT+'plots/custom.zip' in gallery.targets & lesson.targets
assert 'plotting.html#sec-custom-plot' in atlas.targets
assert {'plot-filter','plot-geom','plot-origin','plot-clear','plot-count'} <= gallery.ids
assert 'plot-gallery.js' in gallery.targets
assert (base/'plots/rotate.html').read_bytes()==Path('examples/plots/exports/rotate.html').read_bytes()
assert ROOT+'plots/rotate.html' in gallery.targets & lesson.targets
for name,(_,title,note,commands) in plot_gallery.ITEMS.items():
    url='plot-gallery.html#plot-'+name
    image='plots/'+name+'.svg'
    assert url in entries and 'plot-'+name in gallery.ids,name
    assert title in entries[url]['section'] or title in entries[url]['text'],name
    assert (base/image).read_bytes()==(plot_gallery.DIRECTORY/'exports'/(name+'.svg')).read_bytes()
    assert plot_gallery.origin(name) in entries[url]['text'], name
    assert image in gallery.enlargements and gallery.images[image],name
    assert ROOT+url in pdf_targets,name
    if image in lesson.images:
        assert image in lesson.enlargements and ROOT+url in lesson.targets,name
for name,*_ in plot_gallery.ROWS:
    assert 'plot-gallery.html#plot-'+name in atlas.targets,name
import language_atlas
language_page=pages['language-atlas.html']
assert 'language-search' in language_page.ids and 'assets/language.js' in language_page.targets
assert (base/'assets/language.js').read_bytes()==Path('assets/language.js').read_bytes()
for entry in ('model-language.html#sec-local-extension','language-atlas.html#sec-local-modules'):
    assert 'lab.assay' in entries[entry]['text'],entry
assert 'model-language.html#sec-lab-projects' in entries
labkit='extensions/lab.zip'
with ZipFile(base/labkit) as kit:
    files=language_atlas.lab_files()
    assert sorted(kit.namelist())==sorted(files)
    for name,path in files.items():
        assert kit.read(name)==path.read_bytes(),name
for lesson in (language_page,pages['model-language.html']):
    assert labkit in lesson.targets or ROOT+labkit in lesson.targets
assert ROOT+labkit in pdf_targets
lang_entries=language_atlas.entries()
assert 'language-atlas.html#sec-event-schedule' in entries
for k,r in lang_entries.items():
    for dest,_ in language_atlas.related_links(lang_entries,k):
        assert dest in language_page.ids and '#'+dest in language_page.targets,(k,dest)
        assert ROOT+'language-atlas.html#'+dest in pdf_targets,(k,dest)
    key='lang-'+k
    url='language-atlas.html#'+key
    assert key in language_page.ids and r['label'] in entries[url]['text'],k
    if k in language_atlas.MODULES:
        for _,file in language_atlas.module_links(k):
            assert file in language_page.targets and ROOT+file in pdf_targets,file
            if file.startswith('extensions/'):
                original=language_atlas.BUNDLED/Path(file).name
                assert (base/file).read_bytes()==original.read_bytes()
                if file.endswith(('.lua','.mantra')):
                    assert original.read_text() in entries[url]['text'],file
    if r['group']!='Diagnostics':
        assert r['guide'] and r['samples'],k
        for _,sample,link in r['samples']:
            assert sample in entries[url]['text'] and link in language_page.targets,k
        for name,detail in r['guide']:
            assert name+' '+detail.replace('`','') in entries[url]['text'],k
    assert ROOT+url in pdf_targets,k
    if r['example']!='-':
        assert 'model-library.html#dsl-'+r['example'] in language_page.targets,k
for name in language_atlas.DSL.values():
    assert 'language-atlas.html#'+language_atlas.location(name) in atlas.targets
assert 'language-atlas.html#language-search' in library_html.targets
# Absolute public URLs to atlas anchors must resolve in this edition too.
for page in pages.values():
    for target in page.targets:
        assert not target.startswith('https://mantra-opnca.github.io/mantra-book/'),target
        if target.startswith(ROOT) and '#' in target:
            target=urlsplit(target)
            assert target.fragment in pages[Path(target.path).name].ids,target
print('Verified',len(pages),'pages and PDF:',stamp)
