"""Compact, searchable field guides projected from MANTRA's document reader."""
from concurrent.futures import ThreadPoolExecutor
from html import escape
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT/'reference/artifact-fields.json'
NOTES = ROOT/'reference/artifact-notes.tsv'
TOPICS = ROOT/'reference/artifact-topics.tsv'
EXAMPLES = ROOT/'reference/artifact-examples.tsv'
LINKS = {
    'data-binding': [('study-data.html#sec-build-binding','Build this profile from a CSV'),
                     ('artifacts.html#sec-binding-fields','Interpret the source columns'),
                     ('artifacts.html#doc-data-binding-report','Read the report')],
    'events': [('study-data.html#sec-binding-export','Create events from a table'),
               ('artifacts.html#doc-data-binding','Declare the mapping')],
    'data-binding-report': [('study-data.html#sec-binding-export','Compare the source and events'),
                            ('artifacts.html#doc-data-binding','Check the mapping')],
    'model-package': [('artifacts.html#sec-package-requirements','Package fields and accepted doses')],
    'vpc-request': [('artifacts.html#sec-document-edit','Change an interval')],
    'adppk-import': [('study-data.html#sec-study-data-2','Binding ADPPK records')],
}


def sentence(text):
    """Keep short self-contained schema notes. Exclude source paths and development history."""
    text=' '.join(text.split())
    text=re.sub(r'\s*\((?:issue |issues )?#[^()]*\)','',text,flags=re.I)
    text=re.sub(r'\s*\(\s*\)','',text)
    if not text or len(text)>440 or re.search(
        r'#\d|(?i:docs/|crates/|validation/|fixtures/|/users/|/home/|/tmp/|github.com|'
        r'\b(?:formerly|previously|currently|future|now|yet|legacy|TODO)\b)',text):
        return ''
    return text


def describe(node):
    """Type and finite choices. Keep discriminator labels distinct from literal strings."""
    if 'constant' in node:
        return 'fixed '+json.dumps(node['constant'],ensure_ascii=False)
    if node.get('allowed'):
        return ' or '.join(json.dumps(v,ensure_ascii=False) for v in node['allowed'])
    kind=node['type']
    if kind=='choice':
        alt=node['alternatives']
        labels=[]
        for option in alt['options']:
            sub=option.get('node',{})
            if 'allowed' in sub or 'constant' in sub:
                label=describe(sub).removeprefix('fixed ')
            elif sub.get('type')=='choice' and not alt.get('tag'):
                label=describe(sub)
            else:
                label=option['label']
            labels.append(label)
        prefix=alt['tag']+' options' if 'tag' in alt else 'alternatives'
        if len(labels)==2 and labels[-1]=='null' and labels[0].startswith(('alternatives (','"', 'kind options (')):
            kind=labels[0]+' or null'
        else:
            kind=prefix+' ('+', '.join(labels)+')'
    if 'element' in node:
        inner=describe(node['element'])
        kind=('array of ' if kind=='array' else 'map to ')+{'object':'objects','string':'strings','integer':'integers','number':'numbers'}.get(inner,inner)
    if node.get('nullable'):
        kind+=' or null'
    return kind


def field(node):
    result={'path':node['pointer'],'type':describe(node),'required':node.get('required',False)}
    description=sentence(node.get('description',''))
    if description:
        result['note']=description
    for annotation in node.get('annotations',[]):
        if annotation['source']=='schema_default':
            result['default']=annotation['value']
    constraints=[v for v in node.get('constraints',[]) if v not in ('no other fields','format double')]
    if constraints:
        result['limits']=constraints
    children=node.get('element',node).get('fields',[])
    if children:
        result['members']=[v['name'] for v in children]
    if node.get('alternatives',{}).get('tag'):
        options=node['alternatives']['options']
        choices={v['label']:[f['name'] for f in v.get('node',{}).get('fields',[])
                              if f.get('required') and f['name']!=node['alternatives']['tag']] for v in options}
        if any(choices.values()):
            result['variants']={k:v for k,v in choices.items() if v}
    return result


def project(view):
    node=view['node']
    result={'schema':view['schema_id'],'context':{r['name']:sentence(r['description']) for r in view.get('context',[])}}
    if node['type']=='object':
        groups=[('Fields',node)]
    elif node['type']=='choice':
        groups=[(o['label'],o['node']) for o in node['alternatives']['options']]
    elif node['type']=='array':
        groups=[('Each list item',node)]
    else:
        raise ValueError(view['key'])
    result['groups']={}
    for name,row in groups:
        if row['type']=='array':
            fields=[field(row['element'])]
        else:
            fields=[field(f) for f in row['fields']]
        if view['key']=='data-binding':
            for f in row['fields']:
                if f['name'] in ('columns','units'):
                    fields.extend(field(v) for v in f['fields'])
        result['groups'][name]=fields
    return result


def capture(exe,docs):
    def one(name):
        raw=subprocess.check_output([exe,'document','show','--schema',name,'--depth',
                                     '4' if name=='data-binding' else '3','--format','json'])
        view=json.loads(raw)
        assert view['key']==name
        return name,project(view)
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(one,sorted(docs)))


def verify_binary(exe,docs,refresh=False):
    actual=capture(exe,docs)
    if refresh:
        SNAPSHOT.write_text(json.dumps(actual,ensure_ascii=False,indent=2)+'\n')
    saved=load(docs)
    changed=[name for name,doc in actual.items() if doc!=saved.get(name)]
    if changed:
        raise SystemExit('Review the artifact field guides for '+', '.join(changed))
    print('Checked the field guides for',len(saved),'documents.')


def load(docs):
    saved=json.loads(SNAPSHOT.read_text())
    assert set(saved)==set(docs),'Regenerate the artifact guides with the document catalog'
    for key,doc in saved.items():
        assert doc['schema']==docs[key]['schema_id'],key
        for group,rows in doc['groups'].items():
            paths={v['path'] for v in rows}
            assert rows and len(rows)==len(paths),(key,group)
    return saved


def annotate(saved):
    seen=set()
    for line in NOTES.read_text().splitlines():
        key,path,meaning=line.split('\t')
        assert (key,path) not in seen
        seen.add((key,path))
        matches=[f for rows in saved[key]['groups'].values() for f in rows if f['path']==path]
        assert matches,(key,path)
        for f in matches:
            f['note']=meaning
    for key,doc in saved.items():
        assert any(row.get('note') for rows in doc['groups'].values() for row in rows),key
    return saved


def topics(docs):
    result={}
    chapters={r['key'] for r in json.loads((ROOT/'contents.json').read_text())}
    for line in TOPICS.read_text().splitlines():
        title,chapter,note,names=line.split('\t')
        assert chapter in chapters and names and note,title
        for name in names.split():
            assert name not in result,name
            result[name]=(title,chapter,note)
    assert set(result)==set(docs),('Assign a topic to each artifact',set(docs)^set(result))
    return result


def examples(docs,exe=None):
    found={}
    for line in EXAMPLES.read_text().splitlines():
        name,path=line.split('\t')
        doc=json.loads((ROOT/path).read_text())
        assert name not in found and doc['schema_version']==docs[name]['schema_id'],name
        if exe:
            subprocess.run([exe,'document','check','--schema',name,'--file',ROOT/path],
                           stdout=subprocess.DEVNULL,check=True)
        found[name]=(path,doc)
    return found


def controls(index):
    names=sorted({t for t,_,_ in index.values()})
    return ('<div class="artifact-filters"><label>Analysis or task<select id="artifact-topic">'
            '<option value="">All topics</option>'+
            ''.join('<option>'+escape(t)+'</option>' for t in names)+
            '</select></label><label>How to use it<select id="artifact-route">'
            '<option value="">All documents</option><option value="generic">Document editor</option>'
            '<option value="specialized">Model editor</option>'
            '<option value="read_only">Read only</option></select></label></div>'
            '<p id="artifact-empty" hidden>No matches. <button type="button">Clear filters</button></p>')


def printed(docs):
    groups={}
    for key,(title,chapter,note) in topics(docs).items():
        groups.setdefault((title,chapter,note),[]).append(key)
    output=['## Documents by task {#sec-artifact-directory}',
            'Each heading links to the discussion in the book. Select a document name for the field guide, including the choices, schema defaults and example values available for that document.']
    for (title,chapter,note),names in sorted(groups.items()):
        output.append('### ['+title+'](https://book.mantra.tools/'+chapter+'.html)')
        output.append(note)
        output.append(' · '.join('[`'+key+'`](https://book.mantra.tools/artifacts.html#doc-'+key+')' for key in names))
    return '\n\n'.join(output)


def example_value(sample,path):
    if not sample:
        return ''
    value=sample[1]
    for key in path[1:].split('/'):
        if not isinstance(value,dict) or key not in value:
            return ''
        value=value[key]
    text=json.dumps(value,ensure_ascii=False)
    if isinstance(value,dict) and len(text)>112 and 'kind' in value:
        return 'kind = '+str(value['kind'])
    return text if len(text)<=112 else ''


def markup(text):
    return re.sub(r'`([^`]+)`',r'<code>\1</code>',escape(text))


def field_id(name,path,alternative=''):
    return 'doc-'+name+'--'+(alternative+'--' if alternative else '')+path.lstrip('/').replace('/','--').replace('*','item')


def field_html(name,row,alternative,sample):
    path=row['path']
    anchor=field_id(name,path,alternative)
    label='Each operation' if path=='/*' else path
    parts=[f'<dt id="{anchor}"><a href="#{anchor}">{escape(label)}</a></dt>',
           '<dd><span class="field-kind">'+escape(row['type'])+'</span>']
    if 'limits' in row:
        parts.append(' · '+escape(', '.join(row['limits'])))
    if 'note' in row:
        parts.append('<div>'+markup(row['note'])+'</div>')
    if 'members' in row and not (name=='data-binding' and path in ('/units','/columns')):
        parts.append('<div>Fields include '+', '.join('<code>'+escape(x)+'</code>' for x in row['members'])+'.</div>')
    for choice,fields in row.get('variants',{}).items():
        parts.append('<div><code>'+escape(choice)+'</code> requires '+', '.join('<code>'+escape(x)+'</code>' for x in fields)+'.</div>')
    if 'default' in row:
        value=json.dumps(row['default'],ensure_ascii=False)
        parts.append('<div>Schema default <code>'+escape(value)+'</code></div>')
    value=example_value(sample,path)
    if value and not row['type'].startswith('fixed '):
        parts.append('<div class="example-value">Example <code>'+escape(value)+'</code></div>')
    parts.append('</dd>')
    return ''.join(parts)


def render(name,meta,guide,topic,sample,links):
    key='doc-'+name
    title,chapter,note=topic
    route=meta['authoring']['kind']
    schema=meta['schema_id']
    pieces=[f'<details id="{key}" class="atlas-item artifact" data-topic="{escape(title)}" data-route="{route}">',
            '<summary><code>'+escape(name)+'</code><span>'+escape(meta['title'].removeprefix('MANTRA '))+'</span></summary>',
            '<div class="atlas-content"><p class="artifact-nav"><a href="#'+key+'">Permalink</a> · '+
            '<a href="'+chapter+'.html">'+escape(title)+'</a></p>',
            '<p>'+escape(note)+'</p>']
    if name in LINKS:
        pieces.append('<p>'+' · '.join(f'<a href="{u}">{escape(label)}</a>' for u,label in LINKS[name])+'</p>')
    pieces.append('<p><code>'+escape(schema)+'</code> · '+escape(meta['role'].replace('_',' '))+'</p>')
    if route=='generic':
        pieces.append('<p>Start a draft with <code>mantra document new --schema '+escape(name)+' --draft draft.json</code>.</p>')
    elif route=='specialized':
        pieces.append('<p>Use the <a href="structural-models.html#sec-model-build">model editor</a> or <a href="language-atlas.html#lang-model">model language</a>.</p>')
    else:
        assert route=='read_only',name
        pieces.append('<p>Read only. MANTRA writes this document.</p>')
    if guide['context']:
        pieces.append('<p>Context for <a href="commands.html#cmd-document-check">document check</a></p><ul>'+
                      ''.join('<li><code>--context '+escape(role)+'=PATH</code> '+markup(desc)+'</li>' for role,desc in guide['context'].items())+'</ul>')
    if sample:
        pieces.append('<p><a href="https://github.com/mantra-opnca/mantra-book/blob/main/'+sample[0]+'">Complete example</a> · <code>'+sample[0]+'</code></p>')
    if links:
        pieces.append('<p>Read by '+' · '.join('<a href="commands.html#'+a+'">'+escape(b)+'</a>' for a,b in links)+'</p>')
    for group,rows in guide['groups'].items():
        alt=group if len(guide['groups'])>1 else ''
        if alt:
            pieces.append('<p><strong>'+escape(alt)+'</strong></p>')
        for parent in (['','/columns','/units'] if name=='data-binding' else ['']):
            subset=[row for row in rows if row['path'].rsplit('/',1)[0]==parent]
            if group=='Each list item':
                pieces.append('<dl>'+field_html(name,rows[0],alt,sample)+'</dl>')
                continue
            for required in [True,False]:
                members=[row for row in subset if row['required']==required]
                if not members:
                    continue
                heading=('Required' if required else 'Optional')+(' in '+parent if parent else ' fields')
                show=required and len(members)<=8
                pieces.append('<details class="field-section"'+(' open' if show else '')+'><summary>'+
                              heading+' ('+str(len(members))+')</summary><dl>')
                pieces.extend(field_html(name,row,alt,sample) for row in members)
                pieces.append('</dl></details>')
    previous=meta.get('legacy_versions',[])
    if previous:
        pieces.append('<p>Other versions accepted by the reader · '+', '.join(escape(v) for v in previous)+'</p>')
    return ''.join(pieces)


def search_text(html):
    from html import unescape
    return ' '.join(unescape(re.sub('<[^>]*>',' ',html)).split())
