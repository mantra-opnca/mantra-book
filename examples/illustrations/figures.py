"""Render book illustrations in memory. Use --write to replace the checked-in SVGs."""
import argparse
import re
from xml.etree import ElementTree

import applications
import joint
import foundations
import inference
import planning
import optimization
from draw import ROOT, data, drawn

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--write',action='store_true')
args = parser.parse_args()

items = data('../contents.json')
for group, plots in [
    (foundations, ('history','censoring','laplace','steps','shared','nuisance')),
    (planning, ('limits','bands','frontier','rounding')),
    (optimization, ('structure','gap','handover')),
    (inference, ('age','scores','weights','approximation','penalty','exchange','errors')),
    (joint, ('potency','clocks','assessments','decoding','items','item_checks')),
    (applications, ('states','studies','pairing','intervention','decisions','project','remote')),
]:
    for plot in plots:
        getattr(group, plot)()

by_key={i['key']:i for i in items}
for name,key in drawn.items():
    entry=by_key[key]
    filename='assets/'+name+'.svg'
    source=(ROOT/'chapters'/(entry['key']+'.qmd')).read_text()
    image=ElementTree.parse(ROOT/filename).getroot()
    assert image.find('{*}title').text and image.get('viewBox'), filename
    assert filename in entry['evidence'], (name,'missing evidence')
    assert source.count('('+filename+')')==1, filename
    assert re.search(r'\]\('+re.escape(filename)+r'\)\{#fig-'+name+r' fig-alt="[^"]{30,}"\}',source), filename
print(f'Checked {len(drawn)} illustrations, placement, evidence and alternative text.')
