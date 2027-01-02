"""Check chapter quantities, source projection, shell listings and image dependencies offline."""
from copy import deepcopy
from html import unescape
import re
import json
import subprocess
import unittest

import library_page as page
import construction
import model_views
import endpoint_laws
from model_library import load, output, recipe, finding


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.models = cls.data['entries']
        cls.notes = page.notes(cls.data)

    def test_complete(self):
        for e in self.models.values():
            with self.subTest(model=e['slug']):
                self.assertIn('example.toml', e['inputs'])
                self.assertIn('model.json', e['inputs'])
                self.assertIn('events.json', e['inputs'])
                self.assertIn('README.md', e['inputs'])
                if e['authoring']:
                    self.assertIn(e['authoring']['script'], e['inputs'])
                for w in e['workflows']:
                    if not ('expect_exit' in w or 'figure' in w):
                        self.assertIn('expected/'+output(w), e['inputs'])
                body = page.entry_html(e,self.notes[e['slug']])
                dsl=[]
                slug=e['slug']
                for name,v in page.studies_for(slug):
                    self.assertIn(f'library/{name}.zip',body)
                    dsl.append('mantra dsl check study.mantra\nmantra dsl fit study.mantra --output fit.json')
                    for file in v['files']:
                        if file.endswith('.mantra'):
                            dsl.append((page.studies.DIR/name/file).read_text().rstrip())
                if slug in page.studies.MODULES:
                    dsl.extend([f'mantra dsl expand {slug}.mantra -o expanded.mantra --report expansion.json',
                                (page.studies.MOD/(slug+'.mantra')).read_text()])
                for name,r in e['dsl'].items():
                    if 'reason' in r:
                        self.assertIn('DSL export unavailable',body)
                    else:
                        dsl.extend([r['text'].rstrip(),page.dsl_commands(name,r)])
                        self.assertIn(r['file'],page.terms(e,self.notes[e['slug']]))
                blocks = re.findall(r'<pre><code>(.*?)</code></pre>',body,re.S)
                self.assertEqual([unescape(re.sub('<[^>]+>','',s)) for s in blocks],
                                 [model_views.commands(e).rstrip(),*dsl,construction.script(e).rstrip(),recipe(e).rstrip(),page.check(e)])
                build = construction.script(e)
                self.assertIn('mantra model new ',build)
                self.assertIn(e['semantic_hash'],build)
                self.assertTrue(recipe(e).startswith(build.removesuffix(')\n')))
                self.assertNotRegex(recipe(e),r'\$d/[\w.-]*model\.json|build\.sh|examples\.py')
                self.assertIn(page.DECISION[e['slug']],page.terms(e,self.notes[e['slug']]))
                subprocess.run(['sh','-n'],input=build,text=True,check=True)
                subprocess.run(['sh','-n'],input=recipe(e),text=True,check=True)
                for w in page.figures(e):
                    self.assertIn(w['name'],page.lineage(e,w))
                    self.assertIn(page.art(e,w),body)
                for r in e['references']:
                    self.assertIn(page.citation(r),page.terms(e,self.notes[e['slug']]))

    def test_fit_summary_selectors(self):
        # A dotted result path is a custom harness selection. Do not drop
        # these selectors when projecting example.toml into the book.
        for name,slug,workflow in page.studies.jobs():
            result=workflow['result']
            if 'summary' in workflow or any('.' in field for field in result):
                self.assertEqual(set(result),set(workflow.get('summary',[])),name)

    def test_dsl_drift(self):
        from unittest.mock import patch
        slug=construction.ORAL
        records=json.loads(construction.INDEX.read_text())
        for field in ['input','sha256','semantic_hash']:
            altered=deepcopy(records)
            altered[slug]['dsl']['model.json'][field]='0'*64
            with patch.object(construction,'INDEX') as index:
                index.read_text.return_value=json.dumps(altered)
                with self.assertRaises(AssertionError):
                    construction.attach(deepcopy(self.models))

    def test_dsl_limitation(self):
        e=deepcopy(self.models[construction.ORAL])
        e['dsl']['model.json']={'reason':'Example restriction <test>'}
        panel=page.dsl_panel(e)
        self.assertIn('DSL export unavailable',panel)
        self.assertIn('&lt;test&gt;',panel)
        self.assertNotIn(' download',panel)

    def test_structures_and_laws(self):
        for slug,e in self.models.items():
            with self.subTest(model=slug):
                diagram = model_views.panel(e,page.listing)
                subprocess.run(['sh','-n'],input=model_views.commands(e),text=True,check=True)
                m = e['view']['map']
                self.assertEqual(diagram.count('class="map-cell '),len(m['relations']))
                self.assertEqual(diagram.count('class="map-self"'),len(m['nodes']))
                for r in m['relations']:
                    key = slug+'-'+r['display_id']
                    self.assertIn('href="#rel-'+key+'"',diagram)
                    self.assertIn('id="rel-'+key+'"',diagram)
                laws = endpoint_laws.endpoint_panel(e)
                self.assertEqual(re.findall(r'data-endpoint="([^"]+)"',laws),list(e['endpoints']))
                self.assertGreaterEqual(laws.count('class="law-eq"'),len(e['endpoints']))
        oral = self.models['one-compartment-oral']
        self.assertIn('rate = Ka_i * depot',model_views.panel(oral,page.listing))
        self.assertIn('(<i>b</i> <i>F</i>)²',endpoint_laws.endpoint_panel(oral))
        ehc = model_views.panel(self.models['enterohepatic-recirculation'],page.listing)
        self.assertIn('kind-state_dependency',ehc)
        self.assertNotIn('kind-transfer',ehc)
        self.assertIn('TREC_i',ehc)
        for slug,expected in [('hmm-fev1-pro-bivariate','RHO_E'),('weibull-tte-exposure','Shape'),
                              ('irt-mixed-item-3pl','LC_REC'),('zero-inflated-counts','LOGIT_ZERO'),
                              ('pkpd-composition','pd.R'),('joint-pk-tte-alectinib','FU')]:
            self.assertIn(expected,endpoint_laws.endpoint_panel(self.models[slug]))
        self.assertRaises(ValueError,endpoint_laws.observation,oral,{'kind':'unknown'})

    def test_parameter_tables(self):
        for slug,e in self.models.items():
            with self.subTest(model=slug):
                body = page.entry_html(e,self.notes[slug])
                table = page.params(e)
                self.assertEqual(body.count(table),1)
                self.assertIn(f'<details open class="lib-parameters" id="parameters-{slug}">',table)
                self.assertIn(f'href="#parameters-{slug}"',body.split(f'id="run-{slug}"')[1])
                primary = table.split('</table>')[0]
                self.assertEqual(re.findall(r'<th scope="row"><code>(.*?)</code>',primary),
                                 e['parameter_order'])
                self.assertEqual(table.count('<table>'),1+len(e['effects']))
                self.assertEqual(table.count('<th scope="row">'),len(e['parameters'])+sum(
                    len(b['names'])*(len(b['names'])+1)//2 for b in e['effects']))

    def test_recycling_parameters(self):
        e = self.models['enterohepatic-recirculation']
        fit, = page.fits(e)
        rows = {row[0]:row[1:] for row in page.parameter_rows(e,fit)}
        self.assertEqual(rows['TREC'][:3],('h',7.9,7))
        self.assertEqual(round(rows['TREC'][3],2),7.83)
        self.assertEqual(round(rows['TREC'][4],3),0.126)
        self.assertEqual({k for k,row in rows.items() if row[5]},{'KA','CLD','VP','KB'})
        self.assertIn('EHC',page.terms(e,''))
        broken = deepcopy(fit)
        del broken['result']['estimates']['parameters']['TREC']
        self.assertRaises(AssertionError,page.parameter_rows,e,broken)
        neural = self.models['neural-covariate-effect']
        self.assertNotIn('>held<',page.params(neural))
        self.assertIn('>held<',page.params(self.models['qsp-ligand-receptor-signal']))
        self.assertIn('= SHIFT_E_PBO',page.params(self.models['hmm-fev1-arm-split']))
        self.assertIn('Class weights',page.params(self.models['population-mixture']))

    def test_local_inputs(self):
        iv = recipe(self.models['one-compartment-iv-bolus'])
        self.assertLess(iv.index('rebuilt-check.json'),iv.index('cp model.json fit.model.json'))
        self.assertIn('mantra fit fit.model.json',iv)
        self.assertIn('--child pk=pk.model.json',recipe(self.models['pkpd-composition']))
        self.assertIn('mantra fit naive.model.json',recipe(self.models['site-level-effects']))

    def test_atlas_options(self):
        from atlas import COMMAND, CMD
        for e in self.models.values():
            for w in e['workflows']:
                args = w['args']
                command = COMMAND.match(' '.join(args))[0]
                allowed = {'--'+a['long'] for k in ('global',command)
                           for a in CMD[k]['arguments'] if a.get('long')}
                for word in args:
                    if word.startswith('--'):
                        self.assertIn(word.split('=')[0],allowed,(e['slug'],command,word))

    def test_interpretation(self):
        iv = self.models['one-compartment-iv-bolus']
        self.assertEqual(iv['parameters']['CL'],[5,'L/h'])
        fit, = page.fits(iv)
        self.assertEqual(fit['start']['CL'],3)
        self.assertEqual(round(fit['result']['estimates']['parameters']['CL'],2),5.17)
        self.assertEqual(page.figures(iv)[0]['image']['counts'],{'total':27})
        hmm, = page.fits(self.models['hmm-fev1-pro-bivariate'])
        self.assertEqual(page.fit(hmm)[2:],(False,False))
        mixture = self.models['population-mixture']
        self.assertTrue(page.fit(page.fits(mixture)[0])[3])
        qsp = self.models['qsp-ligand-receptor-signal']
        self.assertEqual(qsp['records']['missing_observation'],1)
        self.assertEqual(qsp['records']['excluded_observation'],1)
        self.assertEqual({page.fit(w)[0] for w in page.fits(qsp)},
                         {'WeightedResidualCost','DeterministicMechanisticLikelihood'})
        box = self.models['transform-both-sides-box-cox']
        image, = page.figures(box)
        self.assertEqual(box['subjects']*image['image']['replicates'],4800)
        self.assertTrue(image['image']['failures'])
        self.assertIn('fit-lbfgs →',page.lineage(self.models['irt-adas-cog-reduced'],
                                                 page.figures(self.models['irt-adas-cog-reduced'])[-1]))

    def test_unknowns_and_refusals(self):
        intervals = [dict(observed=x,lower=1,upper=2) for x in [None,1,2,3]]
        results = finding(dict(schema_version='categorical', replicates=30,
                               strata=[dict(bins=[dict(proportions=intervals)])]))
        self.assertEqual(results['counts'],dict(total=4,undefined=1,outside=1))
        record = deepcopy(self.models['michaelis-menten-elimination'])
        self.assertIn('grep -F --',recipe(record))
        record['workflows'][0]['args'].append('$(date)')
        self.assertRaises(ValueError,recipe,record)
        record['workflows'][0]['args'][-1]='{unknown.out}'
        self.assertRaises(KeyError,recipe,record)


if __name__=='__main__':
    unittest.main()
