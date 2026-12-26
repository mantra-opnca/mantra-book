"""Add a per-figure recipe from the same registry used by the redraw command."""
import json
import re
from pathlib import Path

RECIPES=json.loads(Path('examples/figures.json').read_text())
IMAGE=re.compile(r'^!\[.*?\]\(assets/([\w-]+)\.svg\)\{#fig-.*?}$',re.M)
BASE='https://github.com/mantra-opnca/mantra-book'


def chapter(key, web=True):
    source=Path('chapters',key+'.qmd').read_text()

    def note(match):
        name=match[1]
        entry=RECIPES[name]
        image=match[0]
        if not web:
            url=f'https://book.mantra.tools/{key}.html#recipe-{name}'
            return image.replace('](assets/',f' [Reproduction instructions]({url})](assets/',1)
        source=entry['source']
        assert Path(source).is_file()
        commands=entry.get('commands',[])
        steps=''
        if commands:
            steps=('Run from a fresh copy of the [book repository]('+BASE+').\n\n'
                   '~~~sh\n'+'\n'.join(commands)+'\n~~~\n\n')
        original='Original export' if name=='project-vpc' else 'Published SVG'
        return (image+'\n\n::: {#recipe-'+name+' .figure-recipe}\n'
                '<details>\n<summary>Reproduce this figure</summary>\n\n'
                +entry['guide']+'\n\n'+steps+
                'To redraw the book figure, start at the repository root in a new shell. '
                'Choose an unused output name.\n\n~~~sh\n'
                f'python3 examples/redraw.py {name} copy.svg\n~~~\n\n'
                f'[Generator]({BASE}/blob/main/{source}) · '
                f'[{original}](assets/{name}.svg) · '
                '[Inputs and instructions](technical-reading.qmd#sec-reproduce)\n\n'
                '</details>\n:::')

    return IMAGE.sub(note,source)


def check(items):
    names=[]
    for item in items:
        for name in IMAGE.findall(Path('chapters',item['key']+'.qmd').read_text()):
            names.append(name)
            assert all(p in item['evidence'] for p in [
                'assets/'+name+'.svg','examples/figures.json','examples/redraw.py',
                RECIPES[name]['source']]),name
    assert sorted(names)==sorted(RECIPES)
