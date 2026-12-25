"""Check calculations offline and the numerical claims against a supplied validation tree."""
import argparse
import json
import math
from pathlib import Path

# Numeric excerpts from the corresponding validation tables, independent of prose and paths.
studies = {
    'multi_endpoint_likelihood_contributions': [
        ('DV_Parent',93.310609), ('DV_Metabolite',216.791255),
        ('subject-02',.2006,.1897,4.655341,4.707222), ('total',313.445549)],
    'saddle_reset': [('0.001',-270.20974), ('rtr',639.70787,391.4925738,94.91)],
    'frem_geometry': [('sparse_complete',.6266,.6584,'200/200','193/200'),
                      ('sparse_complete',.3187,.3363)],
    'posterior_sbc': [('NUTS',1000,298,294,1446)],
    'saem': [('s002',1.005,839), ('seed 1',.0163), ('seed 2',.0091), ('seed 3',.0224)],
    'importance_em': [('314',1770,'-6.09e-05','7.67e-04')],
    'aggregate_integration': [('centred',6.24677729,6.24675765), ('centred',6.24675768),
                              ('prior_centred',6.26067293), ('prior_centred',6.24605483),
                              ('fixed nominal visit','5.14e-02','4.47e-01')],
    'qsp_sbi': [('1185 of 2000','12 of 693'), ('1202 of 2000','3 of 693'),
                ('1216 of 2000','0 of 693')],
    'decision_uncertainty': [('expected_over_parameter_draws',.24502155),
                             ('worst_case_over_draws',.31678682), ('worst_case_over_draws',.29249375),
                             ('optimum',79.7979), ('ln CL',63.4506), ('ln V',16.3473),
                             ('ln Ka',-.788229), ('Var(D*)',9.63546)],
    'causal_er': [('ordinary support verdicts','7/7','5/13'),('support operator','1/7','0/13')]
}
# Generating ratio code, positive, unqualified, uncertainty failed, completed.
cells = [('080',17,174,1,325), ('090',265,170,1,329), ('125',16,181,1,318)]


def source_check(root):
    validation=root/'validation'
    for study,rows in studies.items():
        lines=(validation/study/'README.md').read_text().splitlines()
        for values in rows:
            if not any(all(str(v) in line for v in values) for line in lines if line.startswith('|')):
                raise SystemExit(f'Revisit the numerical example for {study}, evidence changed: {values}')
    d=json.loads((validation/'mie_bioequivalence/reports/calibration_sir.json').read_text())
    for code,positive,unqualified,failed,complete in cells:
        row,=[r for r in d['characteristics'] if r['truth']=='high_'+code and r['candidate']=='n24_rich']
        assert row['studies']==500 and row['be_passes']==positive
        assert row['status_counts']==dict(analysed=complete,uncertainty_failed=failed,
                                           uncertainty_unqualified=unqualified)
    print('Checked 11 validation studies against the supplied MANTRA checkout.')


def calculations():
    assert abs(93.310609+216.791255-6.049885+9.393571-313.445549)<2e-6
    assert round(2.289186*1.494898/2.063178,4)==1.6587
    assert round(1.071835*1.494898/.926619,4)==1.7292
    bw,ba=(.6-.5*.1)/.75,(.1-.5*.6)/.75
    assert round(1-bw*.6-ba*.1,4)==.5867
    assert abs(.3571+.3187-.0492-.6266)<1e-12
    assert round((.54+1.2)/36,4)==.0483
    assert round(1/(.3**2+.7**2/99),2)==10.53
    assert round((200/225)**(1/3),4)==.9615
    assert round(math.sqrt(9.63546),3)==3.104
    assert round(math.sqrt(.0028/(200*100))*100,3)==.037
    for row,rate,after in zip(cells,[.034,.530,.032],[.052,.803,.050],strict=True):
        _,positive,unqualified,failed,complete=row
        assert complete+failed+unqualified==500
        assert round(positive/500,3)==rate and round(positive/(500-unqualified),3)==after
    assert round(265/329,3)==.805


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    calculations()
    if args.source:
        source_check(args.source)
