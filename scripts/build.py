"""Assemble both formats from the same source and verified review notices."""
import json, os, shutil, subprocess, sys, datetime
from pathlib import Path
from reviews import review, fingerprint, REPO
from figure import plot
from evergreen import check
import atlas
import language_atlas
import model_library, library_page
import recipes
import plot_gallery
import method_sources
import epigraphs
epigraphs.verify()

root=Path(__file__).resolve().parents[1]
os.chdir(root)
subprocess.run([sys.executable,'scripts/test_coverage.py'],check=True)
subprocess.run([sys.executable,'examples/worked/figures.py'],check=True)
subprocess.run([sys.executable,'examples/language/check.py','--offline'],check=True)
subprocess.run([sys.executable,'examples/records/check.py','--offline'],check=True)
items=json.loads(Path("contents.json").read_text())
recipes.check(items)
subprocess.run([sys.executable,'examples/methods/figure.py'],check=True)
reviews=json.loads(Path("reviews.json").read_text())
assert len(items)==len({x['key'] for x in items})
count=len(atlas.MAIN)
assert all((i<count)==(x['part']!='Appendices') for i,x in enumerate(items))
assert set(reviews['comments']).issubset(x['key'] for x in items)
subprocess.run([sys.executable,'examples/events/check.py','--offline'],check=True)
assert plot()==Path('assets/oral.svg').read_text()
sys.path.insert(0,str(root/'examples/oral'))
from generate import trial
assert trial()==json.loads(Path('examples/oral/events.json').read_text())
subprocess.run([sys.executable,'examples/adapter/study.py','--offline'],check=True)
subprocess.run([sys.executable,'examples/oral/verify.py'],check=True)
subprocess.run([sys.executable,'examples/profiles/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/estimation/integrate.py'],check=True)
subprocess.run([sys.executable,'examples/inference/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/inference/predictive.py'],check=True)
subprocess.run([sys.executable,'examples/selection/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'scripts/code_palette.py'],check=True)
subprocess.run([sys.executable,'examples/advanced/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/applications/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/workflow/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'scripts/evergreen.py'],check=True)
subprocess.run([sys.executable,'scripts/test_reviews.py'],check=True)
subprocess.run([sys.executable,'scripts/test_atlas.py'],check=True)
subprocess.run([sys.executable,'scripts/test_library.py'],check=True)
subprocess.run([sys.executable,'examples/longitudinal/figures.py'],check=True)
subprocess.run([sys.executable,'examples/longitudinal/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/appendices/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/geometry/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/illustrations/figures.py'],check=True)
subprocess.run([sys.executable,'examples/geometry/figures.py'],check=True)
subprocess.run([sys.executable,'examples/investigations/check.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/investigations/figures.py'],check=True)
import release
release.check_record()
source=release.activate() if ('MANTRA_SOURCE' in os.environ or 'MANTRA_BIN' in os.environ) else root/'.offline-source'
subprocess.run([sys.executable,'examples/shape/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/shape/figures.py'],check=True)
subprocess.run([sys.executable,'examples/shape/occasion/study.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/shape/occasion/figures.py'],check=True)
from catalog import local_binary
binary=local_binary(source)
subprocess.run([sys.executable,'examples/plots/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/methods/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
import guides
guides.verify(source if source.is_dir() else None)
library=model_library.load(source if source.is_dir() else None)
if source.is_dir():
    import construction
    construction.verify(library['entries'],source)
subprocess.run([sys.executable,'examples/evidence/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/pbpk/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
sources=method_sources.load()
if source.is_dir() and method_sources.project(source)!=sources:
    raise SystemExit('Review the MANTRA credits and refresh the method index.')
if 'MANTRA_SOURCE' in os.environ and not source.is_dir():
    raise SystemExit('MANTRA_SOURCE must point to a MANTRA checkout')
subprocess.run([sys.executable,'examples/variability/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/planning/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/optimization/check.py','--offline',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/neural/check.py','--arithmetic',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/investigations/evidence.py',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/aggregate/check.py','--arithmetic',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
for comparison in ('check_oral','check_alternatives','visits'):
    subprocess.run([sys.executable,f'examples/comparisons/{comparison}.py','--arithmetic'],check=True)
subprocess.run([sys.executable,'examples/comparisons/evidence.py',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
if binary:
    from catalog import check_binary
    check_binary(binary,source if source.is_dir() else None)
elif source.is_dir():
    from catalog import verify_sources
    verify_sources(source)
revision=os.environ.get('GITHUB_SHA') or subprocess.run(['git','rev-parse','--verify','HEAD'],capture_output=True,text=True).stdout.strip() or 'preview'
date=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
stamp=f'Working Draft · {date} · {revision[:10]}'
title="Population Modeling and Inference with MANTRA"
folder=root/'.build'
web=folder/'html'
pdf=folder/'print'
for path in (web,pdf):
    if path.exists(): shutil.rmtree(path)
    path.mkdir(parents=True)
    shutil.copytree('assets',path/'assets')
    plot_gallery.copy_exports(path)
for file in Path('assets').glob('*'):
    shutil.copy(file,web/file.name)
notice='MANTRA is a research tool and has not been validated for clinical, diagnostic, or regulatory use.'
preface=Path('preface.qmd').read_text().replace('\n\n','\n\n'+notice+'\n\n',1)
(web/'index.qmd').write_text(f"""---
toc: false
---

# Preface {{.unnumbered}}

::: {{.frontispiece}}
{stamp}

Population Modeling and Inference *with MANTRA*
:::

[Download the working PDF](mantra-book.pdf) · [Part I](part-1.qmd) · [Chapter 1](introduction.qmd) · [Command atlas](commands.qmd) · [Language atlas](language-atlas.qmd) · [Example models](model-library.qmd) · [Review status](review.qmd)

{preface}
""")
footer=f'\n\n<footer class="intended-use">{notice}</footer>\n'
index=['# Review status {.unnumbered}',stamp,'A draft can be read before human review. “Example arithmetic checked” refers to calculations in the text. “Example reproduced” identifies a run with MANTRA. Neither designation implies independent replication of a cited validation study. The linked issues describe the remaining work.']
contents=[]
print_toc=[]
print_chapters=[]
part_index=0
last=None
for i,item in enumerate(items):
    key=item['key']
    chapter=item['title']
    stage=item['stage']
    part=item['part']
    code=str(i+1) if i<count else chr(65+i-count)
    if last!=part:
        index.append(f"## {part} {{.unnumbered}}")
        print_toc.append(('{{< pagebreak >}}\n\n' if part.startswith('IV.') else '')+'**'+part+'**')
        if i==count:
            contents.append("  appendices:")
        else:
            chapters=[(n,c) for n,c in enumerate(items,1) if c['part']==part]
            filename='part-'+str(part_index+1)+'.qmd'
            (web/filename).write_text(epigraphs.opening(part_index,part,chapters,True)+footer)
            contents.extend(['    - part: '+filename,'      chapters:'])
            print_chapters.append(epigraphs.opening(part_index,part,chapters,False))
            part_index+=1
        last=part
    contents.append(('        ' if i<count else '    ')+'- '+key+'.qmd')
    human=review(item,reviews)
    checks="Library indexed, see individual results" if key==model_library.KEY else "No example checked"
    record=reviews['examples'].get(key)
    if record:
        if fingerprint(key)!=record['digest']:
            checks="Example changed, rerun pending"
        elif record.get('kind')=='arithmetic':
            checks="Example arithmetic checked"
        else:
            checks="Example reproduced with "+record['version']
    note=f"**{stage}** · {human} · {checks}"
    issue=f"https://github.com/{REPO}/issues/{item['issue']}"
    index.append(f"[{code}. {chapter}]({key}.qmd) · [Issue {item['issue']}]({issue})  \n{note}")
    printed=atlas.link_terms(plot_gallery.expand(key,recipes.chapter(key,False),False),False)
    body=atlas.link_terms(plot_gallery.expand(key,recipes.chapter(key),True))
    if i<count:
        body+=atlas.related(i,body,items,True)
        printed+=atlas.related(i,printed,items,False)
    else:
        nav=' · '.join(f"[{chr(65+j)}. {x['title']}]({x['key']}.qmd)" for j,x in enumerate(items[count:]) if x!=item)
        body='::: {.appendix-links}\n'+nav+'\n:::\n\n'+body
        if key=='commands':
            body=body.replace(':::\n\n',':::\n\n<!-- INSERT ATLAS -->\n\n',1)
        if key==language_atlas.KEY:
            language_atlas.verify(binary,source if source.is_dir() else None)
            printed=printed.replace(language_atlas.MARKER,'[Search the online index](https://book.mantra.tools/language-atlas.html#language-search). The printed entries follow the worked translations and link to the corresponding online entries.')+'\n\n'+language_atlas.printed()
        if key==method_sources.INDEX:
            bibliography=method_sources.markdown(sources)
            body+=bibliography
            printed+=bibliography
        if key==model_library.KEY:
            body=library_page.worked_iv(body,library)
            printed=library_page.worked_iv(printed,library)
            printed=printed.replace(library_page.MARKER,library_page.printed(pdf,library))
        if key=='artifacts':
            printed+='\n\n'+atlas.artifact_fields.printed(atlas.DOC)
        if key=='commands':
            printed+='\n\n'+atlas.print_index()
    print_toc.append(f"{code}. {chapter} ({stage.lower()})")
    if stage=='Outline':
        body=f"[Scope and review criteria]({issue}).\n\n"+body
    elif stage in ['Draft','In review','Complete']:
        if i==count:
            print_chapters.append('~~~{=typst}\n#counter(heading).update(0)\n#set heading(numbering: "A.1")\n~~~\n\n'+f"# {chapter}\n\n> {note}\n\n{printed}")
        else:
            print_chapters.append(f"# {chapter}\n\n> {note}\n\n{printed}")
    else:
        raise ValueError(stage)
    metadata='---\ntoc: false\n---\n\n' if key=='plot-gallery' else ''
    (web/(key+'.qmd')).write_text(metadata+f"# {chapter} {{#sec-{key}}}\n\n> {note}\n\n{body}"+footer)
(web/'review.qmd').write_text('\n\n'.join(index)+footer)
(web/'_quarto.yml').write_text(Path('book.yml').read_text().replace('    # CONTENTS','\n'.join(contents)))
(pdf/'mantra-book.qmd').write_text(f"""---
title: "{title}"
subtitle: "{stamp}"
format:
  typst:
    papersize: a4
    code-block-bg: "#e6ece8"
    fontsize: 11pt
    number-sections: true
    section-numbering: "1.1"
    include-in-header:
      text: |
        #show heading: set text(fill: rgb("#124f4e"))
        #show raw.where(block: false): set text(fill: rgb("#005f59"))
        #show raw.where(block: true): set block(breakable: false)
        #show table: set block(breakable: false)
        #set par(leading: 0.75em)
execute:
  enabled: false
---

# Preface {{.unnumbered}}

{preface}

{{{{< pagebreak >}}}}

# Contents of the working edition {{.unnumbered}}

"""+'\n\n'.join(print_toc)+'\n\n{{< pagebreak >}}\n\n'+'\n\n{{< pagebreak >}}\n\n'.join(print_chapters))
def render(path,*args):
    with subprocess.Popen(['quarto','render',*args],cwd=path,stderr=subprocess.PIPE,text=True) as child:
        bad_math=False
        for line in child.stderr:
            sys.stderr.write(line)
            if 'Could not convert TeX math' in line:
                bad_math=True
        if child.wait() or bad_math:
            raise SystemExit('Quarto render or math conversion failed')
# Preserve published titles verbatim, including wording discouraged in the book's own prose.
check([*web.glob('*.qmd'),pdf/'mantra-book.qmd'],
      titles=[work['title'].rstrip('.') for work in sources['works'].values()])
render(pdf,'mantra-book.qmd')
shutil.copy(pdf/'mantra-book.pdf',web/'mantra-book.pdf')
render(web)
atlas.insert(web/'_book',items)
language_atlas.insert(web/'_book')
library_page.insert(web/'_book',library)
gallery=web/'_book/plot-gallery.html'
plot_gallery.write_kit(gallery.parent)

# Quarto can attach the first gallery heading and introduction to the
# appendix landing page. Keep the construction method and layers with
# the searchable figure as well as the visible filter.
def index_gallery(path):
    index=json.loads(path.read_text())
    by_url={row['href']:row for row in index}
    for name,(group,title,_,_) in plot_gallery.ITEMS.items():
        row=by_url['plot-gallery.html#plot-'+name]
        row['section']=title
        method=plot_gallery.origin(name)
        if method not in row['text']:
            layers=', '.join(dict.fromkeys(plot_gallery.INDEX[name]['layers']))
            intro=f"{title}\n{method}. {plot_gallery.ANALYSES[group]} Layers {layers}."
            row['text']=intro+'\n'+row['text']
    path.write_text(json.dumps(index,ensure_ascii=False))

index_gallery(web/'_book/search.json')

shutil.copy('assets/plot-gallery.js',gallery.parent/'plot-gallery.js')
shutil.copy('examples/plots/exports/rotate.html',gallery.parent/'plots/rotate.html')
gallery.write_text(gallery.read_text().replace('</body>','<script src="plot-gallery.js"></script></body>'))
shutil.copy(pdf/'mantra-book.pdf',web/'_book'/'mantra-book.pdf')
print('Built',stamp,flush=True)
