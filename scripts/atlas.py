"""Compose accessible command and document entries, stable anchors and Quarto search records."""
from html import escape
import json
from pathlib import Path
import re
from catalog import SNAPSHOT, validate, has_r, r_name

DATA=json.loads(SNAPSHOT.read_text())
validate(DATA)
CMD=DATA['commands']
DOC=DATA['documents']
ROOT='https://mantra-opnca.github.io/mantra-book/'
MAIN=['fit','bind-data','model show','model add-effect','model set-residual-error','simulate',
      'evaluate-population','optimizers','fit-pipeline','laplace-adequacy','identifiability','uncertainty',
      'vpc','screen-covariates','discriminate study','prior predictive','information','imm','fit',
      'postre bank','decode','aggregate moments','qsp fit','design-sampling','design','causal-er','mie-be',
      'project find','job status','project starter-plotset']
EXTRA=['cases','troubleshooting','interchange','notation','artifacts','cases','technical-reading',
       'technical-reading','migration','troubleshooting','notation','technical-reading','cases','migration',
       'cases','notation','technical-reading','cases','technical-reading','migration','artifacts',
       'artifacts','interchange','cases','cases','notation','cases','artifacts','troubleshooting','cases']
BY_CHAPTER={
 1:'commands references',2:'bind-data validate-data units',3:'inspect-model model-events lower-model',
 4:'inspect-occasions',6:'generate-events simulate outputs metrics',7:'evaluate-population evaluate-point objective-decomposition',
 8:'fit optimizers benchmark-fit',9:'inspect-segmentation fit-pipeline',10:'laplace-adequacy',
 11:'explore explore-sensitivity information geometry identifiability structural-identifiability',
 12:'uncertainty sir',13:'vpc nca-check diagnostics',14:'screen-covariates search-covariates frem',
 15:'held-out-density screen-models discriminate',16:'prior',18:'imm',20:'postre propose-effect',
 21:'compose compose-stage compose-rebind-events decode score classify',22:'aggregate',
 23:'spatial-refinement qsp reduce',24:'design-sampling',25:'design',26:'causal-er',27:'mie-be design-mie-be',
 28:'project verify-bundle',29:'global job site status ui',30:'plot',31:'schema document',37:'exchange'}
PARENTS={c:n for n,cmds in BY_CHAPTER.items() for c in cmds.split()}


def chapter(name):
    if name.startswith('model '):
        return 4 if 'effect' in name or 'covariance' in name else 5 if 'residual' in name else 3
    if name.startswith('project ') and any(t in name for t in ('figure','theme','plotset','starter')):
        return 30
    return PARENTS[name.split()[0]]


def anchor(name):
    return 'cmd-'+name.replace(' ','-')


def option(name,arg):
    return anchor(name)+('--'+arg['long'] if arg.get('long') else '-arg-'+arg['id'].replace('_','-'))


def spelling(a):
    return '--'+a['long'] if a.get('long') else a['value_name']


def format_help(s):
    return re.sub(r'`([^`]+)`',r'<code>\1</code>',escape(s))


def href(path,label):
    return '<a href="'+escape(path)+'">'+escape(label)+'</a>'


def code(s):
    return '<code>'+escape(str(s))+'</code>'


def order(a):
    return (a.get('positional',1000),a['id'])


def search(path,key,title,label,text):
    url=path+'.html#'+key
    return dict(objectID=url,href=url,title=title,section=label,text=text)


def render_command(name,c,items,searches,uses):
    key=anchor(name)
    title='Global options' if name=='global' else 'mantra '+name
    args=sorted(c['arguments'],key=order)
    synopsis=[title]
    for a in args:
        if a.get('positional') or a['required']:
            word=spelling(a)
            if a.get('long') and a.get('value_name'):
                word+=' '+a['value_name']
            synopsis.append(word if a['required'] else '['+word+']')
    if any(not a['required'] and a.get('long') for a in args):
        synopsis.append('[OPTIONS]')
    num=chapter(name)
    target=items[num-1]
    out=[f'<details class="atlas-item" id="{key}"><summary>{code(title)}</summary>',
         '<div class="atlas-content">',href('#'+key,'Permalink')+' · '+
         href(target['key']+'.html',target['title'])+' · '+href('#cmd-global','Global options'),
         '<p>'+code(' '.join(synopsis))+'</p>','<p><strong>Command help</strong></p><p>'+format_help(c['about'])+'</p>']
    r=r_name(name) if has_r(name,c) else ''
    if r:
        searches.append(search('commands','r-'+r,'Command atlas',r,r+'() · '+title))
        out.append(f'<span id="r-{r}"></span>')
    out+=['<p>Result · '+code(c['result'])+(' &nbsp; R · '+code(r+'()') if r else '')+'</p>','<dl>']
    terms=[title,r,c['about']]
    for a in args:
        aid=option(name,a)
        word=spelling(a)
        terms.extend([word,a['id']])
        tags=['Required' if a['required'] else 'Optional',a['value_type']]
        if a['action']=='append':
            tags.append('repeatable')
        if a.get('positional'):
            tags.append('position '+str(a['positional']))
        if a.get('long') and a['action']!='set_true' and a.get('value_name'):
            word+=' '+a['value_name']
        parts=[' · '.join(tags)]
        if 'default_values' in a:
            parts.append('Default '+', '.join(map(code,a['default_values'])))
        if 'possible_values' in a:
            parts.append('Choices '+', '.join(map(code,a['possible_values'])))
        if a.get('documents'):
            for doc in a['documents']:
                uses.setdefault(doc,[]).append((aid,title+' '+spelling(a)))
            parts.append('Documents '+', '.join(href('artifacts.html#doc-'+d,d) for d in a['documents']))
        elif 'not_a_document' in a:
            parts.append(escape(a['not_a_document'].replace('_',' ')))
        if a.get('help'):
            parts.append(format_help(a['help']))
        out.append(f'<dt id="{aid}">'+href('#'+aid,word)+'</dt><dd>'+'<br>'.join(parts)+'</dd>')
        if a.get('long'):
            searches.append(search('commands',aid,title+' '+spelling(a),spelling(a),title+' '+spelling(a)+' '+a.get('help','')))
        terms.extend(a.get('possible_values',[]))
        terms.append(a.get('help',''))
    out+=['</dl>','<a href="#atlas-search">Find another command</a></div></details>']
    searches.append(search('commands',key,'Command atlas',title,' '.join(terms)))
    return ''.join(out)


def render_doc(name,c,uses,searches):
    key='doc-'+name
    labels=[c['title'],c['schema_id'],c['role'],c['authoring']['kind']]
    links=uses.get(name,[])
    searches.append(search('artifacts',key,'Artifact atlas',name,' '.join([name,*labels,*[x[1] for x in links]])))
    return (f'<details id="{key}" class="atlas-item"><summary>'+code(name)+'</summary><div class="atlas-content">'+
        href('#'+key,'Permalink')+'<p>'+escape(c['title'])+' · '+code(c['schema_id'])+
        '</p><p>Role · '+code(c['role'])+' &nbsp; Authoring · '+code(c['authoring']['kind'])+'</p>'+
        '<p>'+code('mantra document show --schema '+name)+'</p>'+
        ('<p>Command arguments</p>'+' · '.join(href('commands.html#'+a,b) for a,b in links) if links else '')+
        '</div></details>')


def insert(base,items):
    import shutil
    shutil.copyfile('assets/atlas.js',base/'atlas.js')
    searches=[]
    uses={}
    html={'commands': [render_command(k,CMD[k],items,searches,uses) for k in sorted(CMD,key=lambda n:(n!='global',n))]}
    html['artifacts']=[render_doc(k,DOC[k],uses,searches) for k in sorted(DOC)]
    for page,parts in html.items():
        p=base/(page+'.html')
        text=p.read_text()
        noun='commands and options' if page=='commands' else 'documents and commands'
        marker='<!-- INSERT ATLAS -->'
        assert text.count(marker)==1,page
        controls=f"""<div class="atlas"><div class="atlas-tools">
        <label for="atlas-search">Find {noun}</label>
        <input type="search" id="atlas-search" autocomplete="off" placeholder="Search by name or description">
        <span role="status" id="atlas-count"></span></div>"""
        p.write_text(text.replace(marker,controls+''.join(parts)+'</div><script defer src="atlas.js"></script>'))
    path=base/'search.json'
    path.write_text(json.dumps(json.loads(path.read_text())+searches,ensure_ascii=False))


def print_index():
    lines=['## Command index {.unnumbered}','',
           'The links open the argument lists in the online edition. The global options apply across command families.','']
    groups={}
    for name in sorted(CMD):
        group=name.split()[0] if ' ' in name else 'General'
        groups.setdefault(group,[]).append(name)
    for key in ['General',*sorted(set(groups)-{'General'})]:
        lines+=['### '+key+' {.unnumbered}','']
        entries=['[`'+name+'`]('+ROOT+'commands.html#'+anchor(name)+')' for name in groups[key]]
        for pos in range(0,len(entries),10):
            lines+=[' · '.join(entries[pos:pos+10]),'']
    return '\n'.join(lines)


def related(i,body,items,web):
    def link(key,txt,fragment=''):
        return '['+txt+']('+((key+'.qmd') if web else (ROOT+key+'.html'))+fragment+')'
    names=[MAIN[i]]
    found=re.findall(r'\bmantra ([a-z][a-z0-9-]*(?: [a-z][a-z0-9-]*)?)',body)
    for name in found:
        if name not in CMD:
            name=name.split()[0]
        if name in CMD and name not in names:
            names.append(name)
    appendix=EXTRA[i]
    links=[link('commands','`'+n+'`','#'+anchor(n)) for n in names]
    links.append(link(appendix,next(item['title'] for item in items if item['key']==appendix)))
    return '\n\n'+'**Appendices**  \n'+' · '.join(links)+'\n'


def validate_examples(items):
    for item in items:
        text=Path('chapters',item['key']+'.qmd').read_text()
        for block in re.findall('~~~(?:sh|bash)\\n(.*?)~~~',text,re.S):
            for row in block.replace('\\\n',' ').splitlines():
                if not row.startswith('mantra '):
                    continue
                words=row.split()[1:]
                if words[0].startswith('-'):
                    continue
                name=' '.join(words[:2])
                name=name if name in CMD else words[0]
                if name not in CMD and '--help' in words:
                    continue
                assert name in CMD,(item['key'],row)
                groups=[CMD[name],CMD['global']]
                if name=='project new-step' and ' -- ' in row:
                    groups.append(CMD[words[words.index('--command')+1]])
                valid={spelling(a) for c in groups for a in c['arguments']}
                for flag in re.findall(r'(?:^|\s)(--[\w-]+)',row):
                    assert flag=='--help' or flag in valid,(item['key'],name,flag)


def link_terms(text):
    """Link the first inline mention in each section. Leave runnable blocks unchanged."""
    chunks=re.split(r'(^~~~[^\n]*\n[\s\S]*?^~~~\s*$|^## .*?$)',text,flags=re.M)
    seen=set()
    def term(m):
        words=m[1].split()
        name=' '.join(words[:2])
        if name not in CMD:
            name=words[0]
        if name not in CMD or name in seen:
            return m[0]
        seen.add(name)
        return '['+m[0]+'](commands.qmd#'+anchor(name)+')'
    for i,s in enumerate(chunks):
        if s.startswith('## '):
            seen.clear()
        elif not s.startswith('~~~'):
            chunks[i]=re.sub(r'(?<!\[)`mantra ([a-z][^`\n]*)`',term,s)
    return ''.join(chunks)
