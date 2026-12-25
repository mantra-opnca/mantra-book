"""Tests for stale options, removed commands, schema links and changed definitions."""
from copy import deepcopy
import json
from pathlib import Path
import unittest, hashlib
from atlas import CMD, DOC, DATA, anchor, option, chapter, validate_examples, MAIN
from catalog import drift, validate

items=json.loads(Path('contents.json').read_text())


class AtlasTest(unittest.TestCase):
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
        self.assertEqual(len(MAIN),30)
        self.assertTrue(set(MAIN)<=CMD.keys())
        ids=[]
        for name,c in CMD.items():
            self.assertIn(chapter(name),range(len(items)))
            ids.append(anchor(name))
            ids.extend(option(name,a) for a in c['arguments'])
        self.assertEqual(len(set(ids)),len(ids))
        self.assertIn('cmd-fit--population-objective',ids)
        self.assertIn('cmd-project-starter-plotset--fit',ids)
        for item in items[30:]:
            self.assertNotEqual(item['stage'],'Outline')
            self.assertIn('reference/catalog.json',item['evidence'])

if __name__=='__main__':
    unittest.main()
