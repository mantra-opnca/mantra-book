"""Insert native MANTRA exports and executable listings into both editions."""
import json
from pathlib import Path
import re
import shutil
import sys
import textwrap
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
DIRECTORY=ROOT/'examples/plots'
sys.path.insert(0,str(DIRECTORY))
from gallery import ANALYSES, PROJECT, FRAMES, ROWS, entries, origin
from prepare import STEPS
sys.path.pop(0)

BASE='https://book.mantra.tools/'
REPO='https://github.com/mantra-opnca/mantra-book/blob/main/examples/plots/'
INDEX=json.loads((DIRECTORY/'exports/index.json').read_text())['figures']
ITEMS={row[0]:row[1:] for row in entries()}

KIT=('profile.csv','custom.sh','custom.py','summarize.py')

def copy_exports(dest):
    plots=dest/'plots'
    plots.mkdir()
    for name in ITEMS:
        shutil.copyfile(DIRECTORY/'exports'/(name+'.svg'),plots/(name+'.svg'))

def write_kit(site):
    with ZipFile(site/'plots/custom.zip','w') as kit:
        for filename in KIT:
            kit.write(DIRECTORY/filename,filename)

def cli_blocks():
    script=(DIRECTORY/'custom.sh').read_text()
    sections=re.split(r'^# ([a-z]+)\n',script,flags=re.M)
    return dict(zip(sections[1::2],map(str.strip,sections[2::2])))

def shell(commands):
    # Wrap only between shell words. Quoted Python snippets below stay intact.
    lines=[]
    for cmd in commands:
        if '$(' in cmd:
            lines.append(cmd.replace('$(python3 -c ', '$(python3 -c \\'+'\n  '))
        else:
            lines.append((' \\'+'\n  ').join(textwrap.wrap(cmd,66,break_long_words=False,break_on_hyphens=False)))
    return '~~~sh\n'+'\n'.join(lines)+'\n~~~'

def picture(name,web,chapter=False):
    group,title,note,commands=ITEMS[name]
    caption=note if chapter else title+'. '+note
    if chapter:
        caption+=' [Reproduce this figure]('+BASE+'plot-gallery.html#plot-'+name+')'
    alt=title+'. '+note
    return f'![{caption}](plots/{name}.svg)'+'{#fig-'+('lesson-' if chapter else 'gallery-')+name+' fig-alt="'+alt+'"}'

def lesson(text,web):
    done=set()
    def include(m):
        action,keys=m.groups()
        parts=keys.split()
        if action=='cli':
            return '~~~sh\n'+'\n'.join(cli_blocks()[part] for part in parts)+'\n~~~'
        if action=='show':
            return '\n\n'.join(picture(name,web,True) for name in parts)
        if action=='run':
            commands=[]
            for name in parts:
                source={'project':PROJECT,'frames':FRAMES}.get(name)
                if source is None: source=ITEMS[name][3]
                for line in source:
                    if line not in done and not line.startswith('mantra plot observations oral/events.json'):
                        commands.append(line)
                        done.add(line)
            return shell(commands)
        if action=='python':
            return '~~~python\n'+(DIRECTORY/keys).read_text().strip()+'\n~~~'
        if action=='input':
            return '~~~json\n'+(DIRECTORY/keys).read_text().strip()+'\n~~~'
        raise ValueError(action)
    return re.sub(r'^<!-- (show|run|input|python|cli) (.+?) -->$',include,text,flags=re.M)

def gallery(web):
    blocks=[]
    if web:
        blocks.append("""~~~{=html}
<div class="plot-picker" role="search" aria-label="Plot gallery">
<label for="plot-filter">Find a figure</label>
<input type="search" id="plot-filter" placeholder="Try ribbon, forest, or --color-by">
<label for="plot-geom">Layer</label>
<select id="plot-geom"><option value="">All geometries</option></select>
<label for="plot-origin">Construction</label>
<select id="plot-origin"><option value="">All methods</option></select>
<button type="button" id="plot-clear">Clear</button>
<output id="plot-count" aria-live="polite"></output>
</div>
~~~""")
    for name,(group,title,note,commands) in ITEMS.items():
        directory='draw-'+name
        code=[f'python3 examples/plots/prepare.py {directory} {group}',f'cd {directory}',*commands]
        if name=='movie': code+=FRAMES
        geoms=', '.join(dict.fromkeys(INDEX[name]['layers']))
        builder=next((c.split()[2] for c in commands if c.startswith('mantra plot ') and c.split()[2] not in ('theme','render')),'render')
        intro=f'**{origin(name)}.** '+ANALYSES[group]+' **Layers** '+', '.join('`'+g+'`' for g in geoms.split(', '))+'.'
        custom=' [Layer calculations]('+REPO+'layers.py)' if name in ('area','steps','markers') else ''
        links=f'[Builder options]({BASE}commands.html#cmd-plot-{builder}) · [Rendering options]({BASE}commands.html#cmd-plot-render) · [Inputs]({REPO}prepare.py)'+custom
        if name in ('area','steps'):
            links='[Layer calculations]('+REPO+'layers.py) · [Rendering options]('+BASE+'commands.html#cmd-plot-render)'
        if group=='custom':
            code=['mkdir '+directory,'cp examples/plots/custom.sh examples/plots/profile.csv '+directory+'/', 'cd '+directory, 'sh custom.sh']
            links=f'[Build each layer]({BASE}plotting.html#sec-custom-plot) · [CSV and scripts]({BASE}plots/custom.zip) · [Rendering options]({BASE}commands.html#cmd-plot-render)'
        if name=='movie': links='[Turn the surface and step through the frames]('+BASE+'plots/rotate.html) · '+links
        if web:
            setup=([*STEPS['fit']] if group=='simulation' else [])+STEPS[group]
            if group=='custom':
                setup='~~~sh\n'+(DIRECTORY/'custom.sh').read_text().rstrip()+'\n~~~'
                label='CLI commands for both figures, starting with an empty draft'
            else:
                setup=shell(setup)
                label='Commands used to prepare the inputs'
            setup='\n\n<details>\n<summary>'+label+'</summary>\n\n'+setup+'\n\n</details>'
            entry=f'## {title} {{#plot-{name} .unnumbered .plot-entry}}\n\n'+intro+'\n\n'+picture(name,web)+'\n\n'+shell(code)+'\n\n'+links+setup
        else:
            entry='{{< pagebreak >}}\n\n'+f'## {title} {{#plot-{name} .unnumbered}}\n\n'+intro+'\n\n'+picture(name,web)+'\n\n'+shell(code)+'\n\n'+f'[Online recipe and input commands]({BASE}plot-gallery.html#plot-{name})'
        blocks.append(entry)
    return '\n\n'.join(blocks)

def expand(key,text,web):
    if key=='plotting': return lesson(text,web)
    if key=='plot-gallery': return text.replace('<!-- PLOTS -->',gallery(web))
    return text
