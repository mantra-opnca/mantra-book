"""Book views of MANTRA's compiled structural maps and authored endpoint laws."""
from collections import Counter
from html import escape as h
import json
from pathlib import Path
import subprocess
import tempfile

from catalog import local_binary

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT/'reference/model-views.json'
ART = ROOT/'reference/model-views'
WIDTH,HEIGHT = 1450,1850
KINDS = {'modify':'Dose modifier','input':'Input','transfer':'Transfer','removal':'Removal',
         'state_dependency':'Derivative reads state','derive':'Readout','observe':'Observation'}
ROLES = {'dose_modifier':'M','input':'I','state':'S','readout':'A','endpoint':'E','sink':'X'}


def export(binary,path,tmp):
    def run(*args):
        return subprocess.run([binary,*args],check=True,cwd=tmp,stdout=subprocess.PIPE,timeout=30).stdout
    model = json.loads(path.read_text())['scientific_model']
    data = json.loads(run('model','show',path,'--view','map','--format','json'))
    (tmp/'map.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    run('plot','model-map','map.json','--output','figure.json')
    run('plot','render','figure.json','--format','svg','--width',str(WIDTH),'--height',str(HEIGHT),
        '--output','map.svg')
    from model_library import svg_info
    return dict(map=data,laws={ep['id']:ep['likelihood'] for ep in model['endpoints']},
                chains=model.get('hidden_markov_chains',[]),svg=svg_info(tmp/'map.svg')['sha256'])


def collect(source,entries,refresh=False):
    binary = local_binary(source)
    if not binary:
        raise SystemExit('Set MANTRA_BIN or build MANTRA to verify the model maps.')
    binary = Path(binary).resolve()
    result = {}
    if refresh:
        ART.mkdir(exist_ok=True)
    for slug,e in entries.items():
        path = source.resolve()/'examples/models'/slug/'model.json'
        with tempfile.TemporaryDirectory() as work:
            tmp = Path(work)
            view = export(binary,path,tmp)
            assert view['map']['semantic_hash']==e['semantic_hash'],slug
            result[slug] = view
            if refresh:
                (ART/(slug+'.svg')).write_bytes((tmp/'map.svg').read_bytes())
    if refresh:
        INDEX.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    return result


def attach(entries,source=None):
    from model_library import svg_info
    saved = json.loads(INDEX.read_text())
    assert set(entries)==set(saved)=={p.stem for p in ART.glob('*.svg')},'Refresh example maps'
    if source:
        live = collect(source,entries)
        for slug,view in saved.items():
            assert live[slug]==view, f'{slug}: review model map and endpoint laws before refresh'
    for slug,e in entries.items():
        view = saved[slug]
        m = view['map']
        assert m['schema_version']=='mantra.model-map/v1alpha2' and m['profile']=='structural'
        assert m['direction']=='row_source_to_column_target' and m['semantic_hash']==e['semantic_hash'],slug
        assert svg_info(ART/(slug+'.svg'))['sha256']==view['svg'],slug
        assert not any(s in json.dumps(view) for s in ('/Users/','/private/tmp/','file://'))
        nodes = {n['id']:n for n in m['nodes']}
        assert len(nodes)==len(m['nodes']) and all(n['role'] in ROLES for n in nodes.values())
        pairs = set()
        observed = Counter()
        for r in m['relations']:
            assert r['kind'] in KINDS and r['source'] in nodes and r['target'] in nodes
            pairs.add((r['source'],r['target']))
            if r['kind']=='observe':
                observed[nodes[r['target']]['label']]+=1
        assert len(pairs)==len(m['relations'])==len({r['display_id'] for r in m['relations']})
        assert observed==Counter(e['endpoints'].keys())==Counter(view['laws'].keys()),slug
        for name,law in view['laws'].items():
            assert e['endpoints'][name][0]==law.get('family',law['kind'])
        e['view']=view


def publish(directory,e):
    slug = e['slug']
    (directory/(slug+'.map.svg')).write_bytes((ART/(slug+'.svg')).read_bytes())
    (directory/(slug+'.map.json')).write_text(json.dumps(e['view']['map'],indent=2,ensure_ascii=False)+'\n')


def commands(e):
    return '\n'.join(['#!/bin/sh','(','set -eu',f'model="$PWD/examples/models/{e["slug"]}/model.json"',
                     'export PATH="$PWD/target/release:$PATH"',
                     'out=$(mktemp -d "${TMPDIR:-/tmp}/map.XXXXXXXX")',
                     'echo "Map files in $out"', 'cd "$out"',
                     'mantra model show "$model" --view map --format json > map.json',
                     'mantra plot model-map map.json --output figure.json',
                     'mantra plot render figure.json --format svg \\',
                     f'  --width {WIDTH} --height {HEIGHT} --output map.svg',')',''])


def equation(node,relations):
    """Use the compiled expressions. Do not decompose a derivative into inferred transfers."""
    if node['role']=='state':
        return next((line for line in node.get('details',[]) if line.startswith('d(')),'')
    if node['role']=='readout':
        lines = node.get('details',[])+[r['equation'] for r in relations
                if r['target']==node['id'] and 'equation' in r]
        result, = set(lines)
        return result
    return node.get('equation','')


def relation(r,nodes,relations):
    source,target = nodes[r['source']],nodes[r['target']]
    kind = r['kind']
    text = r.get('equation','')
    if kind=='modify':
        text = source['equation']
    elif kind in ('derive','state_dependency'):
        text = equation(target,relations)
        assert text
    elif kind=='input' and not text:
        text = ' '.join(source['details'])
    a,b = h(source['label']),h(target['label'])
    return (f'<b>{r["display_id"]} · {KINDS[kind]}</b> &ensp; {a} → {b}'
            + (f'<code>{h(text)}</code>' if text else ''))


def panel(e,listing):
    m = e['view']['map']
    slug = e['slug']
    nodes = {n['id']:n for n in m['nodes']}
    relations = m['relations']
    pairs = {(r['source'],r['target']):r for r in relations}
    selected = next(r for kind in ('transfer','state_dependency','removal','observe')
                    for r in relations if r['kind']==kind)
    cells = [f'<details id="view-{slug}" class="lib-map"><summary>Model view'
             f'<small>{h(e["title"])}</small></summary>',
             '<p>Read from the source row to the numbered destination column. '
             'Select a relation to see the equation or binding.</p>']
    codes = {x['code'] for x in m['omissions']}
    if 'generic_ode_flows_not_inferred' in codes:
        cells.append('<p class="lib-meta">A P entry means the derivative of the destination reads the source state. '
                     'The differential equations do not uniquely specify transfers.</p>')
    if 'absorption_history_not_addressable' in codes:
        cells.append('<p class="lib-meta">The absorption history enters through an input relation. '
                     'The map has no separate compartment for this history.</p>')
    cells.append('<div class="lib-scroll" tabindex="0" role="region" aria-label="Structural model map">'
                 '<table class="map-grid"><thead><tr><th scope="col">Source ↓ &nbsp; To →</th>')
    for j,node in enumerate(nodes.values(),1):
        cells.append(f'<th scope="col" title="{h(node["label"])}">{j}</th>')
    cells.append('</tr></thead><tbody>')
    for i,n in enumerate(nodes.values(),1):
        cells.append(f'<tr><th scope="row"><span>{i}</span> {h(n["label"])}</th>')
        for t in nodes.values():
            edge = pairs.get((n['id'],t['id']))
            if edge:
                key = edge['display_id']
                desc = f'{key} · {KINDS[edge["kind"]]} · {n["label"]} → {t["label"]}'
                pressed = ' aria-current="true"' if edge==selected else ''
                cells.append(f'<td><a class="map-cell kind-{edge["kind"]}" title="{h(desc)}" '
                             f'aria-label="{h(desc)}" href="#rel-{slug}-{key}"{pressed}>{key}</a></td>')
            elif n==t:
                cells.append(f'<td class="map-self" title="{h(n["role"])}">{ROLES[n["role"]]}</td>')
            else:
                cells.append('<td></td>')
        cells.append('</tr>')
    cells += ['</tbody></table></div>',
              '<div class="map-read" aria-live="polite">'+relation(selected,nodes,relations)+'</div>',
              '<p class="lib-meta">Diagonal · '+' · '.join(
                  f'{letter} {role.replace("_"," ")}' for role,letter in ROLES.items()
                  if any(n['role']==role for n in nodes.values()))+'</p>']
    # Keep the whole ledger readable without scripting, including ODEs with no cross-state edge.
    cells.append('<details class="map-ledger"><summary>Equations and all relations</summary>')
    for n in nodes.values():
        lines = [line for line in n.get('details',[]) if line.startswith(('initial =','d(','accepts:'))]
        if n['role']=='readout':
            lines.append(equation(n,relations))
        for annotation in n.get('annotations',[]):
            if annotation['code']=='model_event_dose':
                lines.append(annotation['text'])
        for line in lines:
            cells.append('<div class="map-line"><code>'+h(line)+'</code></div>')
    for r in relations:
        cells.append(f'<div class="map-line" id="rel-{slug}-{r["display_id"]}">'
                     +relation(r,nodes,relations)+'</div>')
    cells += ['</details>',
              '<p class="lib-meta">Routes describe the inputs the component accepts. The event file gives the '
              'doses in the example. The structural map omits individual parameter expressions, covariates '
              'and random effects. The native map lists all omissions.</p>',
              f'<p><a href="library/{slug}.map.svg">Full MANTRA map</a> · '
              f'<a href="library/{slug}.map.json" download>Map JSON</a> · '
              f'<a href="#errors-{slug}">Endpoint models</a></p>',
              '<details><summary>Reproduce the map</summary><p>Run from the MANTRA root. '
              'The matrix above uses the nodes and relations in <code>map.json</code>. '
              'The native graphic is <code>map.svg</code>.</p>',
              listing(commands(e)), '</details></details>']
    return ''.join(cells)
