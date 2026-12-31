"""Tests for stale options, removed commands, schema links and changed definitions."""
from copy import deepcopy
import json
from pathlib import Path
import unittest, hashlib
from atlas import method_guide, CMD, DOC, DATA, anchor, option, chapter, validate_examples, MAIN
from catalog import drift, validate
from atlas import link_terms, link_shell, ROOT

items=json.loads(Path('contents.json').read_text())


class AtlasTest(unittest.TestCase):
    def test_method_guides(self):
        for name,flag in [('global','generic-ode-solver-value-only'),
                          ('global','generic-ode-solver-higher-order'),
                          ('fit','optimizer'),('fit','population-objective'),
                          ('fit','ode-solver'),('evaluate-population','agq-nodes')]:
            self.assertIn(flag,[a.get('long') for a in CMD[name]['arguments']])
            path,label=method_guide(name,flag)
            page,section=path.split('.html#')
            self.assertIn('{#'+section+'}',Path('chapters',page+'.qmd').read_text())
            self.assertTrue(label)

    def test_in_text(self):
        sentence="`mantra fit` then `fit`, `job sync`, `mantra_fit()` and [`fit`](other.qmd)."
        shell="~~~sh\nmantra fit model.json data.json\n~~~"
        text=sentence+"\n"+shell
        linked=link_terms(text)
        self.assertEqual(linked.count('commands.qmd#cmd-fit)'),2)
        self.assertIn('commands.qmd#cmd-job-sync',linked)
        self.assertIn('commands.qmd#r-mantra_fit',linked)
        self.assertIn(shell,linked)
        self.assertEqual(link_terms(linked),linked)
        printed=link_terms(text,False)
        self.assertEqual(printed.count(ROOT+'commands.html#cmd-fit)'),3)
        self.assertIn(shell,printed)
        self.assertRaises(ValueError,link_terms,'`mantra missing-command`')

    def test_job_arguments(self):
        from unittest.mock import patch
        line='~~~sh\nmantra job submit --profile site.lua -- simulate m e --replicates 2\n~~~'
        with patch('atlas.recipes.chapter',return_value=line):
            validate_examples(items[:1])
        with patch('atlas.recipes.chapter',return_value=line.replace('--profile','--replicates')):
            self.assertRaises(AssertionError,validate_examples,items[:1])
        with patch('atlas.recipes.chapter',return_value=line.replace('--replicates','--replicatez')):
            self.assertRaises(AssertionError,validate_examples,items[:1])

    def test_attribution(self):
        import method_sources as refs
        data=refs.load()
        def links(command):
            return {link for link,title in refs.method_links(data,command)}
        self.assertIn('notation.html#method-nuts',links('fit'))
        self.assertIn('notation.html#method-damped-newton',links('fit'))
        self.assertIn('notation.html#method-bdf',links('global'))
        self.assertNotIn('notation.html#method-nuts',links('simulate'))
        work=data['methods']['nuts']
        self.assertIn('Hoffman',refs.search_text(data,work))
        self.assertIn('Gelman',refs.search_text(data,work))
        bad=deepcopy(data)
        del bad['works']['hoffman2014']
        self.assertRaises(KeyError,refs.validate,bad)

    def test_listing(self):
        code=('<code class="sourceCode bash"><span class="ex">mantra</span> project new-step '
              '<span class="at">--command</span> fit <span class="at">--</span> \\\n'
              '<span class="at">--max-iterations</span> 1\n'
              'python check.py <span class="at">--max-iterations</span> 1</code>')
        linked=link_shell(code)
        self.assertIn('commands.html#cmd-project-new-step--command',linked)
        self.assertEqual(linked.count('commands.html#cmd-fit--max-iterations'),1)
        self.assertIn('commands.html#cmd-fit">fit</a>',linked)

    def test_drift(self):
        for mutate,expected in [
            (lambda d:d['commands'].pop('project starter-plotset'),'project starter-plotset removed'),
            (lambda d:d['commands'].update({'model extra':CMD['model new']}),'model extra added'),
            (lambda d:d['commands']['fit']['arguments'].pop(),'mantra fit changed'),
            (lambda d:next(a for a in d['commands']['fit']['arguments']
                           if a['id']=='max_iterations').update(default_values=['7']),'max_iterations'),
            (lambda d:d['documents'].pop('model-package'),'model-package removed')]:
            altered=deepcopy(DATA)
            mutate(altered)
            self.assertIn(expected,' '.join(drift(DATA,altered)))

    def test_links(self):
        validate(DATA)
        digest=hashlib.sha256(Path('reference/catalog.json').read_bytes()).hexdigest()
        self.assertEqual(digest,json.loads(Path('reference/inputs.json').read_text())['snapshot'])
        validate_examples(items)
        self.assertEqual(len(MAIN),sum(i["part"]!="Appendices" for i in items))
        self.assertTrue(set(MAIN)<=CMD.keys())
        ids=[]
        for name,c in CMD.items():
            self.assertIn(chapter(name),range(1,len(items)+1))
            ids.append(anchor(name))
            ids.extend(option(name,a) for a in c['arguments'])
        self.assertEqual(len(set(ids)),len(ids))
        self.assertIn('cmd-fit--population-objective',ids)
        self.assertIn('cmd-project-starter-plotset--fit',ids)
        for item in items[len(MAIN):]:
            self.assertNotEqual(item['stage'],'Outline')
            self.assertIn('reference/catalog.json',item['evidence'])

if __name__=='__main__':
    unittest.main()
