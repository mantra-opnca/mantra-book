"""Compose accessible command and document entries, stable anchors and Quarto search records."""
from html import escape
import json
from pathlib import Path
import re
import recipes
import artifact_fields
import language_atlas
import method_sources

SOURCES=method_sources.load()
from catalog import SNAPSHOT, validate, has_r, r_name

DATA=json.loads(SNAPSHOT.read_text())
validate(DATA)
CMD=DATA['commands']
DOC=DATA['documents']
ROOT='https://book.mantra.tools/'
CONTENTS=json.loads(Path('contents.json').read_text())
NUMBER={item['key']:n for n,item in enumerate(CONTENTS,1)}
GUIDANCE={
    'introduction': ('fit', 'cases'),
    'study-data': ('bind-data', 'troubleshooting'),
    'structural-models': ('model show', 'interchange'),
    'random-effects': ('model add-effect', 'notation'),
    'observation-models': ('model set-residual-error', 'artifacts'),
    'model-language': ('dsl check', 'language-atlas'),
    'simulation': ('simulate', 'cases'),
    'marginal-likelihood': ('evaluate-population', 'technical-reading'),
    'optimization': ('optimizers', 'technical-reading'),
    'staged-estimation': ('fit-pipeline', 'migration'),
    'convergence': ('laplace-adequacy', 'troubleshooting'),
    'identifiability': ('identifiability', 'notation'),
    'uncertainty': ('uncertainty', 'technical-reading'),
    'diagnostics': ('vpc', 'cases'),
    'covariates': ('screen-covariates', 'migration'),
    'model-selection': ('discriminate study', 'cases'),
    'bayesian-inference': ('prior predictive', 'notation'),
    'monte-carlo': ('information', 'technical-reading'),
    'nonparametric': ('imm', 'cases'),
    'variational': ('fit', 'technical-reading'),
    'high-dimensional': ('postre bank', 'migration'),
    'joint-models': ('decode', 'artifacts'),
    'aggregate-data': ('aggregate moments', 'artifacts'),
    'systems-pharmacology': ('qsp fit', 'interchange'),
    'experimental-design': ('design-sampling', 'cases'),
    'dose-selection': ('design', 'cases'),
    'causal-inference': ('causal-er', 'notation'),
    'bioequivalence': ('mie-be', 'cases'),
    'projects': ('project find', 'artifacts'),
    'execution': ('job status', 'troubleshooting'),
    'plotting': ('plot observations', 'plot-gallery'),
    'figures': ('project starter-plotset', 'cases'),
}
MAIN,EXTRA=zip(*(GUIDANCE[item['key']] for item in CONTENTS if item['part']!='Appendices'))
BY_CHAPTER={
    'introduction': 'commands references update-check',
    'study-data': 'bind-data validate-data units',
    'structural-models': 'inspect-model model-events lower-model',
    'random-effects': 'inspect-occasions',
    'simulation': 'generate-events simulate outputs metrics',
    'marginal-likelihood': 'evaluate-population evaluate-point objective-decomposition',
    'optimization': 'fit optimizers benchmark-fit',
    'staged-estimation': 'inspect-segmentation fit-pipeline',
    'convergence': 'laplace-adequacy',
    'identifiability': 'explore explore-sensitivity information geometry identifiability structural-identifiability',
    'uncertainty': 'uncertainty sir',
    'diagnostics': 'vpc nca-check diagnostics geometric-residuals',
    'covariates': 'screen-covariates search-covariates frem',
    'model-selection': 'average-models held-out-density screen-models discriminate',
    'bayesian-inference': 'prior',
    'nonparametric': 'imm',
    'high-dimensional': 'postre propose-effect',
    'joint-models': 'compose compose-stage compose-rebind-events decode score classify',
    'aggregate-data': 'aggregate',
    'systems-pharmacology': 'spatial-refinement qsp reduce pbpk',
    'experimental-design': 'design-sampling',
    'dose-selection': 'design',
    'causal-inference': 'causal-er',
    'bioequivalence': 'mie-be design-mie-be',
    'projects': 'project verify-bundle',
    'execution': 'global job site status',
    'plotting': 'plot',
    'figures': 'mmf',
    'artifacts': 'schema document',
    'interchange': 'exchange',
    'interfaces': 'ui',
    'model-language': 'dsl',
}
PARENTS={c:NUMBER[key] for key,cmds in BY_CHAPTER.items() for c in cmds.split()}


def chapter(name):
    if name=='model coordinates':
        return NUMBER['optimization']
    if name=='plot decision':
        return NUMBER['dose-selection']
    if name=='plot posterior-trace':
        return NUMBER['bayesian-inference']
    if name in ('model add-network','model apply-network'):
        return NUMBER['high-dimensional']
    if name.startswith('model '):
        return NUMBER['random-effects' if 'effect' in name or 'covariance' in name or 'iov-lumped' in name
                      else 'observation-models' if 'residual' in name else 'structural-models']
    if name.startswith('project ') and any(t in name for t in ('theme','plotset','starter')):
        return NUMBER['plotting']
    if name.startswith('project ') and 'figure' in name:
        return NUMBER['figures']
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


def example_links(items):
    """Collect return links to the sections containing runnable commands."""
    links={}
    for index,item in enumerate(items,1):
        sections=re.split(r'^## (.+?) \{#(sec-[\w-]+)\}$',
                          recipes.chapter(item['key']),flags=re.M)
        number=str(index) if index<=len(MAIN) else chr(64+index-len(MAIN))
        for i in range(1,len(sections),3):
            title,key,body=sections[i:i+3]
            names=dict.fromkeys(re.findall(r'^\s*mantra ('+COMMAND.pattern+r')',body,re.M))
            for name in names:
                links.setdefault(name,[]).append(href(item['key']+'.html#'+key,number+' · '+title))
    for name in ('document new','document set','document choose','document insert','document export','plot validate','plot render'):
        links.setdefault(name,[]).append(href('plotting.html#sec-custom-plot','31 · A custom plot from a CSV file'))
    from plot_gallery import ROWS
    for key,group,builder,title,note in ROWS:
        links.setdefault('plot '+key,[]).append(href('plot-gallery.html#plot-'+key,'Gallery · '+title))
    for key,section in [('theme','plot-style'),('validate','build-plot'),('render','plot-style'),
                        ('frames','plot-frames'),('migrate','plot-export')]:
        links.setdefault('plot '+key,[]).append(href('plotting.html#sec-'+section,'Plotting lesson'))
    return links


def method_guide(name, flag):
    if name=='global':
        if flag=='generic-ode-solver-value-only':
            return 'structural-models.html#sec-ode-stiffness','Stiffness and step counts'
        if flag.startswith('generic-ode-solver-'):
            return 'execution.html#sec-ode-orders','Solvers by derivative order'
        if flag in ('generic-ode-backend','generic-ode-step-budget'):
            return 'execution.html#sec-ode-methods','Integration methods and limits'
        if flag.startswith('generic-ode-'):
            return 'execution.html#sec-ode-tolerance','Tolerances and linear systems'
        if flag=='solver-telemetry':
            return 'execution.html#sec-solver-choice','Comparing solves in a fit'
    if name in ('fit','evaluate-population','fit-pipeline','optimizers'):
        if flag in ('population-objective','expected-curvature'):
            return 'marginal-likelihood.html#sec-objective-choice','Comparing population criteria'
        if flag.startswith('agq-') or flag=='max-quadrature-points':
            return 'marginal-likelihood.html#sec-integration-limits','Grid placement and point limits'
        if flag=='optimizer':
            return 'optimization.html#sec-fit-pairings','Pairing optimizers and objectives'
        if flag in ('rtr-curvature','eta-predictor'):
            return 'optimization.html#sec-step-curvature','Curvature and mode prediction'
        if flag=='ode-solver':
            return 'execution.html#sec-solver-choice','One integration method for a fit'


def render_command(name,c,items,searches,uses,examples):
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
    if name.startswith('dsl '):
        out.append('<p>'+language_atlas.link(language_atlas.DSL[name.split()[1]],'Model language atlas')+'</p>')
    papers=list(method_sources.method_links(SOURCES,name))
    if papers:
        refs=''.join('<li>'+href(path,label)+'</li>' for path,label in papers)
        out.append(f'<details class="atlas-examples"><summary>Method references ({len(papers)})</summary><ul>{refs}</ul></details>')
    if name in examples:
        links=''.join('<li>'+link+'</li>' for link in examples[name])
        out.append(f'<details class="atlas-examples"><summary>Worked examples ({len(examples[name])})</summary><ul>{links}</ul></details>')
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
        guide=method_guide(name,a.get('long') or '')
        if guide:
            parts.append(href(*guide))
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
    language={'model-package':'translation','model-source':'expand','model-expansion':'expand',
              'held-parameter-request':'held','population-prior':'prior'}.get(name)
    html=artifact_fields.render(name,c,FIELDS[name],TOPICS[name],EXAMPLES.get(name),uses.get(name,[]))
    if language:
        html+='<p>'+language_atlas.link(language,'Model language atlas')+'</p>'
    html+=('<p class="schema-command">Inspect a nested field with <code>'+
           href('commands.html#cmd-document-show','mantra document show')+' '+
           href('commands.html#cmd-document-show--schema','--schema')+' '+escape(name)+' --at POINTER</code>.</p></div></details>')
    searches.append(search('artifacts',key,'Artifact atlas',name,artifact_fields.search_text(html)))
    return html


FIELDS=artifact_fields.annotate(artifact_fields.load(DOC))
TOPICS=artifact_fields.topics(DOC)
EXAMPLES=artifact_fields.examples(DOC)


def insert(base,items):
    import shutil
    shutil.copyfile('assets/atlas.js',base/'atlas.js')
    for item in items:
        page=base/(item['key']+'.html')
        page.write_text(link_shell(page.read_text()))
    searches=[]
    uses={}
    examples=example_links(items)
    html={'commands': [render_command(k,CMD[k],items,searches,uses,examples) for k in sorted(CMD,key=lambda n:(n!='global',n))]}
    html['artifacts']=[render_doc(k,DOC[k],uses,searches) for k in sorted(DOC)]
    for page,parts in html.items():
        p=base/(page+'.html')
        text=p.read_text()
        noun='commands and options' if page=='commands' else 'documents, fields and commands'
        marker='<!-- INSERT ATLAS -->'
        assert text.count(marker)==1,page
        controls=f"""<div class="atlas"><div class="atlas-tools">
        <label for="atlas-search">Find {noun}</label>
        <input type="search" id="atlas-search" autocomplete="off" placeholder="Search by name or description">
        <span role="status" id="atlas-count"></span></div>"""
        if page=='artifacts':
            controls+=artifact_fields.controls(TOPICS)
        p.write_text(text.replace(marker,controls+''.join(parts)+'</div><script defer src="atlas.js"></script>'))
    path=base/'search.json'
    existing=json.loads(path.read_text())
    # The section-level Quarto hit otherwise points every author to the top of the list.
    for row in existing:
        if row['href']=='notation.html#sec-method-references':
            row['text']='Method references and contributor roles'
    for key,entry in SOURCES['methods'].items():
        searches.append(search('notation','method-'+key,'Method references',entry['title'],
                               method_sources.search_text(SOURCES,entry)))
    path.write_text(json.dumps(existing+searches,ensure_ascii=False))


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
        text=recipes.chapter(item['key'])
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
                def check_flags(args,commands):
                    valid={spelling(a) for c in commands for a in c['arguments']}
                    for flag in re.findall(r'(?:^|\s)(--[\w-]+)',args):
                        assert flag=='--help' or flag in valid,(item['key'],name,flag)
                if name=='job submit' and '--' in words:
                    pos=words.index('--')
                    child=words[pos+1:]
                    command=' '.join(child[:2])
                    assert child and (command in CMD or child[0] in CMD),row
                    check_flags(' '.join(child),[CMD[command if command in CMD else child[0]],CMD['global']])
                    row=' '.join(words[:pos])
                check_flags(row,groups)


# Resolve the longest catalog name first, so "project show" and "fit-pipeline"
# cannot be mistaken for a shorter prefix. Keep aliases out of the index.
COMMAND=re.compile(r'(?:'+ '|'.join(map(re.escape,sorted(CMD,key=len,reverse=True)))+r')(?=\s|<|$)')
R_CALLS={r_name(n)+'()':'r-'+r_name(n) for n,c in CMD.items() if has_r(n,c)}
OPTIONS={n:{spelling(a):option(n,a) for a in c['arguments'] if a.get('long')}
         for n,c in CMD.items()}


def flag_target(name,flag):
    return OPTIONS[name].get(flag) or OPTIONS['global'].get(flag)


def inline_target(label):
    if label in R_CALLS:
        return R_CALLS[label]
    if label in CMD:
        return anchor(label)
    if label.startswith('mantra '):
        match=COMMAND.match(label[7:])
        if not match:
            raise ValueError('Unknown inline command: '+label)
        return anchor(match[0])
    return None


def link_terms(text,web=True):
    '''Preserve existing links, verbatim examples and non-command identifiers.'''
    page='commands.qmd#' if web else ROOT+'commands.html#'
    def inline(m):
        key=inline_target(m['inline'])
        return '['+m[0]+']('+page+key+')' if key else m[0]

    def replace(m):
        if m['inline']:
            return inline(m)
        block=m[0]
        if web or m['language'] not in ('sh','bash'):
            return block
        names=dict.fromkeys(row[1] for row in re.finditer(
            r'^\s*mantra ('+COMMAND.pattern+r')',block,re.M))
        if not names:
            return block
        return block+'\n\n*Command atlas* · '+' · '.join(
            '[`'+n+'`]('+page+anchor(n)+')' for n in names)

    pattern=(r'^(?P<fence>~~~|```)(?P<language>[^\n]*)\n[\s\S]*?^(?P=fence)[ \t]*$'
             r'|\[[^\]\n]*\]\([^\n)]*\)'
             r'|`(?P<inline>[^`\n]+)`')
    return re.sub(pattern,replace,text,flags=re.M)


def link_shell(html):
    '''Add static links to highlighted shell tokens without changing copyable text.'''
    def link(fragment,key):
        return f'<a class="atlas-token" href="commands.html#{key}">{fragment}</a>'

    def block(match):
        name=forwarded=None
        def token(m):
            nonlocal name,forwarded
            if m['cmd']:
                name=m['cmd']
                forwarded=None
                return link(m[0],anchor(name))
            if not name:
                return m[0]
            flag=m['flag']
            if flag=='--' and forwarded:
                name=forwarded
                return m[0]
            key=flag_target(name,flag)
            if not key:
                return m[0]
            result=link(m['opt'],key)
            if m['child']:
                forwarded=m['child']
                result+=' '+link(forwarded,anchor(forwarded))
            return result

        result=[]
        for line in match[0].splitlines(keepends=True):
            result.append(tokens.sub(token,line))
            if not re.sub('<[^>]+>','',line).rstrip().endswith('\\'):
                name=forwarded=None
        return ''.join(result)

    tokens=re.compile(r'<span class="ex">mantra</span> (?P<cmd>'+COMMAND.pattern+r')'
                      r'|(?P<opt><span class="at">(?P<flag>--[\w-]*)</span>)'
                      r'(?:(?<=--command</span>) (?P<child>'+COMMAND.pattern+r'))?')
    return re.sub(r'<code class="sourceCode bash">.*?</code>',block,html,flags=re.S)
