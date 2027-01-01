"""Verify every published MANTRA gallery recipe. --record replaces the checked exports."""
import argparse
import csv
import hashlib
import json
import re
import os
import sys
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from prepare import STEPS, HERE, EXAMPLES, FILES, prepare, inputs, execute
from gallery import entries, ROWS, VARIANTS, PROJECT, FRAMES

BOOK = EXAMPLES.parent
ARCHIVE = HERE/'exports'
INDEX = ARCHIVE/'index.json'
UTILITY = {'render','theme','validate','migrate','frames'}
GEOMS = set('point line step bar tick ribbon error_bar area rect segment text reference polygon field vector surface'.split())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    return json.loads(path.read_text())

def check_contract(catalog, source):
    names=[name for name,*_ in entries()]
    assert len(names)==len(set(names))
    builders={k.split()[1] for k in catalog['commands'] if k.startswith('plot ')}-UTILITY
    represented={builder.split()[0] for _,_,builder,*_ in ROWS}
    assert represented==builders and len(ROWS)==len(builders),('Missing or retired builders',builders^represented)
    assert all(name==builder.split()[0] for name,_,builder,*_ in ROWS)
    for name,group,title,note,commands in entries():
        assert group in STEPS and note and title
        for line in commands:
            if line.startswith('mantra plot '):
                key=' '.join(line.split()[1:3])
                known={arg.get('long') for arg in catalog['commands'][key]['arguments']}
                flags=set(re.findall(r'--([a-z][-a-z0-9]*)',line))
                assert flags<=known,(key,flags-known)
    if source:
        code=(source/'crates/mantra-plot-spec/src/figure.rs').read_text()
        enum=code.split('pub enum Geom {')[1].split('\n}')[0]
        actual={re.sub(r'(?<!^)([A-Z])',r'_\1',s).lower()
                for s in re.findall(r'^    ([A-Z]\w*)[ ,{]',enum,re.M)}
        assert actual==GEOMS,('Review plot layers',actual^GEOMS)
        for folder,origin in [('qsp','examples/models/qsp-ligand-receptor-signal'),
                              ('frem','validation/covariate_plotset/fixtures')]:
            for f in (HERE/folder).glob('*.json'):
                path=source/origin/f.name
                if f.name=='base.model.json': path=source/'validation/frem/fixtures'/f.name
                if f.name=='search.json': path=path.with_name('covariate-search-request.json')
                assert read(path)==read(f),path
    operations=set(re.findall(r'mantra (document [a-z-]+)',(HERE/'custom.sh').read_text()))
    assert operations and operations <= catalog['commands'].keys()
    assert catalog['documents']['plot-spec']['authoring']['kind']=='generic'
    return {k:digest(json.dumps(v,sort_keys=True).encode()) for k,v in catalog['commands'].items()
            if k in operations or k.startswith('plot ') or (k.startswith('project ') and re.search('theme|plotset|figure|starter',k))}

def check_table():
    with TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,HERE/'summarize.py',EXAMPLES/'oral/events.json'],cwd=tmp,check=True)
        assert (Path(tmp)/'profile.csv').read_bytes()==(HERE/'profile.csv').read_bytes()
    with (HERE/'profile.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert [float(r['hour']) for r in rows]==[0.5,1,2,4,8,12]
    assert all(float(r['p10']) < float(r['median']) < float(r['P01']) < float(r['p90']) for r in rows)
    assert [round(float(rows[4][k]),3) for k in ('p10','median','p90','P01')]==[0.651,0.890,1.269,1.072]
    assert round(float(rows[4]['P01'])-float(rows[4]['median']),3)==0.182

def check_custom(folder,record):
    def spec(name):
        return read(folder/(name+'.spec.json'))
    dots=spec('dots')
    full=spec('cohort')
    assert dots['tables']==full['tables']
    assert dots['layers']==full['layers'][2:] and len(dots['layers'])==1
    band,line,points=full['layers']
    assert [l['geom']['kind'] for l in full['layers']]==['ribbon','line','point']
    assert band['mapping']==dict(x='hour',ymin='p10',ymax='p90')
    assert band['interval']['level']==0.8 and band['interval']['qualification']=={'state':'not_stated'}
    assert line['mapping']==dict(x='hour',y='median') and points['mapping']==dict(x='hour',y='P01')
    with (folder/'profile.csv').open() as f:
        rows=list(csv.DictReader(f))
    columns=full['tables'][0]['columns']
    assert {c['name']:c['values']['data'] for c in columns}=={k:[float(r[k]) for r in rows] for k in rows[0]}
    execute(folder,'python3 custom.py')
    execute(folder,'mantra plot validate python.spec.json')
    alternate=spec('python')
    for doc in (alternate,full):
        assert doc.pop('provenance')['sources'][0]['id']=='profile.csv'
    assert alternate==full
    for name in ('cohort','dots'):
        svg=folder/(name+'.svg')
        if not record:
            assert svg.read_bytes()==(ARCHIVE/svg.name).read_bytes(),name

def replay(folder):
    inputs(folder)
    for group in STEPS:
        prepare(folder,group)
    def load(name):
        return read(folder/name)
    assert all(load(k+'.json')['converged'] for k in ['fit','joint-fit','baseline'])
    # The same invocation creates both versions of the peaks. Each shared file is written once.
    ran=set()
    records={}
    renders={}
    for name,group,title,note,commands in entries():
        for cmd in commands[:-1]:
            if cmd in ran: continue
            if cmd=='mantra plot theme light > light.json':
                (folder/'light.json').write_text(execute(folder,'mantra plot theme light'))
            else:
                execute(folder,cmd)
            ran.add(cmd)
        file=commands[-1].split()[3]
        doc=load(file)
        valid=json.loads(execute(folder,'mantra plot validate '+file))
        assert valid['valid'] and not valid['problems'],file
        render=json.loads(execute(folder,commands[-1]))
        renders[name]=render
        raw=(folder/(name+'.svg')).read_bytes()
        assert render['figure_digest']==valid['digest'] and render['byte_digest']=='sha256:'+digest(raw)
        records[name]=dict(sha256=digest(raw),layers=[l['geom']['kind'] for l in doc['layers']],
                           rows=[len(v.get('data',v.get('codes'))) for t in doc['tables'] for v in [t['columns'][0]['values']]])
    assert len({renders[k]['figure_digest'] for k in ['paper','night','print','observations']})==1
    assert len({renders[k]['theme_digest'] for k in ['paper','night','print','observations']})==4
    assert renders['proof']['figure_digest']==renders['envelope']['figure_digest']
    assert renders['markers']['figure_digest']!=renders['observations']['figure_digest']
    assert load('markers.spec.json')['tables']==load('observations.spec.json')['tables']
    assert records['observations']['rows']==[6,6,6]
    ribbon,median=load('envelope.spec.json')['tables']
    def at_two(t,col):
        data={c['name']:c['values']['data'] for c in t['columns']}
        return round(data[col][data['x'].index(2)],3)
    assert [at_two(ribbon,'ymin'),at_two(median,'y'),at_two(ribbon,'ymax')]==[2.532,2.834,3.090]
    incomplete=load('envelope.spec.json')
    del incomplete['layers'][0]['mapping']['ymax']
    (folder/'missing.json').write_text(json.dumps(incomplete))
    rejected=subprocess.run([os.environ.get('MANTRA_BIN','mantra'),'plot','validate','missing.json'],
                            cwd=folder,text=True,capture_output=True)
    assert rejected.returncode==1 and not json.loads(rejected.stdout)['valid']
    assert 'layers[0].mapping.ymax' in rejected.stdout
    assert all(n in str(load('curves.spec.json')['tables']) for n in ['2.968476 at 1.7','2.889124 at 1.6'])
    assert len(load('slice.spec.json')['tables'][0]['columns'][0]['values']['data'])==25
    maxima,cumulative=load('steps.spec.json')['tables'][0]['columns']
    assert cumulative['values']['data'][-1]==1
    assert sum(x<=2.83 for x in maxima['values']['data'][1:])==15
    assert records['groups']['rows']==records['gradient']['rows']==[560]
    execute(folder,'mantra plot migrate observations.spec.json --output copy.json')
    assert load('copy.json')==load('observations.spec.json')
    execute(folder,'mantra plot render observations.spec.json --format png --width 860 --height 540 --dpi 192 --output proof.png')
    for cmd in FRAMES: execute(folder,cmd)
    assert sorted(p.name for p in (folder/'frames').glob('*.svg'))==['1.svg','2.svg','3.svg']
    assert (folder/'rotate.html').stat().st_size>1000
    subprocess.run(['sh','-ec','\n'.join(PROJECT)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
    original,forest=load('made.json')['plots']
    repeated,=load('repeat.json')['plots']
    changed,=load('changed.json')['plots']
    assert len(forest['sources'])==2 and original['outcome']=='written'
    assert repeated['outcome']=='unchanged' and original['figure_id']!=changed['figure_id']
    assert changed['sources'][0]['attempt_id']==load('lesson/second.json')['attempt_id']
    return records

def check(record=False,offline=False,source=None):
    check_table()
    chapter=(BOOK/'chapters/plotting.qmd').read_text()
    markers=re.findall(r'^<!-- cli (.+?) -->$',chapter,re.M)
    assert ' '.join(markers).split()==re.findall(r'^# ([a-z]+)$',(HERE/'custom.sh').read_text(),re.M)
    signature=check_contract(read(BOOK/'reference/catalog.json'),source)
    if not offline:
        sys.path.insert(0,str(BOOK/'scripts'))
        from catalog import collect
        exe=os.environ.get('MANTRA_BIN','mantra')
        live=check_contract(collect(exe),source)
        assert live==signature,'Review changed executable plotting options in the command atlas.'
        from plot_gallery import lesson
        text=lesson(chapter,True)
        blocks=re.findall(r'^~~~sh\n(.*?)\n~~~$',text,re.M|re.S)
        assert blocks[0]=='python3 examples/plots/prepare.py studio\ncd studio'
        assert json.loads(re.search(r'~~~json\n("frame":.*?)\n~~~',text,re.S)[1].split(':',1)[1])==read(HERE/'frames.json')['design']['frame']
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)/'studio'
            # Run the exact printed commands in order, including the source override.
            subprocess.run([sys.executable,HERE/'prepare.py',folder],check=True)
            subprocess.run(['sh','-ec','\n'.join(blocks[1:])],cwd=folder,check=True,stdout=subprocess.DEVNULL)
            for name in re.findall(r'!\[.*?\]\(plots/([\w-]+)\.svg\)',text):
                assert (folder/(name+'.svg')).is_file(),name
    if record or not offline:
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)/'work'
            records=replay(folder)
            check_custom(folder,record)
            if record:
                ARCHIVE.mkdir(exist_ok=True)
                for name in records:
                    (ARCHIVE/(name+'.svg')).write_bytes((folder/(name+'.svg')).read_bytes())
                html=(folder/'rotate.html').read_bytes()
                (ARCHIVE/'rotate.html').write_bytes(html)
                INDEX.write_text(json.dumps(dict(commands=signature,figures=records,viewer=digest(html)),indent=2)+'\n')
    index=read(INDEX)
    assert signature==index['commands'],'Review changed plot commands and their options before recording the gallery.'
    html=(ARCHIVE/'rotate.html').read_bytes()
    assert digest(html)==index['viewer'] and b'mantra-surface-viewer' in html
    assert b'/Users/' not in html and b'/private/' not in html and b'<script src=' not in html
    names={row[0] for row in entries()}
    assert names==set(index['figures'])=={p.stem for p in ARCHIVE.glob('*.svg')}
    seen=set()
    for name,item in index['figures'].items():
        raw=(ARCHIVE/(name+'.svg')).read_bytes()
        assert digest(raw)==item['sha256'] and ET.fromstring(raw).tag.endswith('svg'),name
        assert b'/Users/' not in raw and b'/private/' not in raw and b'<script' not in raw
        seen.update(item['layers'])
        if not offline:
            for key in ['layers','rows']:
                assert item[key]==records[name][key],(name,key)
    assert seen==GEOMS,GEOMS^seen
    print(f'Checked {len(names)} figures, {len(ROWS)} builders and {len(seen)} geometries.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--record',action='store_true')
    mode.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    check(**vars(args))
