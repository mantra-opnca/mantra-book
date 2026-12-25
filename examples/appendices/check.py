"""Check the appendix calculations and repeat the shell exercises in isolation."""
from math import exp, isclose, log, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import json
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'longitudinal'))
from study import curve, evaluate, normal_grid, losses, load, times, oral


def close(x,y,tolerance=1e-6):
    assert isclose(x,y,abs_tol=tolerance),(x,y)


def calculations():
    package=load(oral/'model.json')['scientific_model']
    p={a['id']:a['value'] for a in package['parameters']}
    cl,v,ka=p['CL'],p['V'],p['KA']
    variance=package['random_effects'][0]['covariance'][0][0]
    close(cl*exp(sqrt(variance)),5.399435)
    close(cl*exp(variance),4.376697)
    close(cl*exp(variance/2),4.184111)
    close(sqrt(exp(variance)-1),.306878)
    k=cl/v
    f=lambda h: curve(8,cl*exp(h),v,ka)
    exact=f(0)*k*(1/(ka-k)-8*exp(-8*k)/(exp(-8*k)-exp(-8*ka)))
    close(exact,-1.20847018,1e-8)
    for h,expected in zip((.1,.01,.001),(-1.20661974,-1.20845166,-1.20846999)):
        close((f(h)-f(-h))/(2*h),expected,1e-8)
    for power in range(1,14):
        h=10.**(-power)
        print(h,(f(h)-f(-h))/(2*h),exact)
    values=[r for r in load(oral/'events.json')['records'] if r['kind']=='observation']
    close(len(values)*log(1000),1243.39595)
    parameters=load(here.parent/'longitudinal/points.json')['parameters']
    def forecasts(history):
        return evaluate(normal_grid(parameters),parameters,history)
    rows=forecasts(times[:4])
    assert len(rows)==6 and rows[2][0]=='P27'
    close(forecasts(())[2][2],.944673)
    close(losses(forecasts(()))[0],.191435)
    close(losses(forecasts((4,)))[0],.069530)
    errors=[(y-m)**2 for _,y,m,*_ in rows]
    close(errors[2]/sum(errors),.588407)
    for row,difference in zip(rows,(.047,-.017,.114,-.070,-.032,-.026)):
        close(row[1]-row[2],difference,.0005)


def exercises(folder):
    def call(*args,fail=False):
        result=run(['mantra',*args],cwd=folder,capture_output=True,text=True)
        if fail:
            assert result.returncode!=0
        else:
            result.check_returncode()
        return result.stdout

    def read(name):
        return load(folder/name)

    for name,limit,ok,value in [('short',1,False,2528.16866),('full',200,True,-197.329445)]:
        call('fit',oral/'model.json',oral/'events.json','--threads','1',
             '--max-iterations',str(limit),'--output',name+'.json')
        report=read(name+'.json')
        ev=report['population_evaluation']
        assert report['converged']==ok and ev['status']=='converged'
        assert ev['objective_name']=='LaplaceContinuous'
        assert ev['evaluated_subjects']==ev['total_subjects']==30 and not ev['failed_subjects']
        close(report['objective'],value,.0001)
        assert len(report['iterations'])==(17 if ok else 1)
    for name,flags,expected in [('base',[],1.322378),('fitted',['--fit','full.json'],.926619)]:
        call('simulate',oral/'model.json',oral/'events.json',*flags,'--output',name+'.json')
        row,=[r for r in read(name+'.json') if r['subject']=='P01' and r['time']==8]
        close(row['observation'],1.071835)
        close(row['prediction'],expected)

    records=here.parent/'records'
    for case,label,failed in [('tied','tied',True),('corrected','ordered',False)]:
        path=label+'-report.json'
        call('bind-data',records/(case+'.csv'),'--binding',records/'binding.json',
             '--output',label+'.json','--report-output',path,fail=failed)
        report=read(path)
        assert report['source_record_count']==9
        assert report['canonical_record_count']==(0 if failed else 12)
        assert report['status']==('failed' if failed else 'success')
        doc=json.loads(call('document','check','--file',path))
        assert doc['key']=='data-binding-report'
        layers={x['layer']:x['state'] for x in doc['layers']}
        assert layers['parse_schema']==layers['typed_version']=='passed'
    assert not (folder/'tied.json').exists()
    call('validate-data','ordered.json')

    call('exchange','sbml-import',here/'loss.xml','--observe','A','--observe','amount(A)',
         '--output','loss.json','--certificate','certificate.json')
    certificate=read('certificate.json')
    assert not certificate['lossy_approved'] and len(certificate['declared_by_import'])==3
    call('simulate','loss.json',here/'times.json','--output','check.json')
    rows=read('check.json')
    assert len(rows)==6
    for endpoint,start in [('A',4),('A_amount',12)]:
        subset=[r for r in rows if r['endpoint']==endpoint]
        assert [r['time'] for r in subset]==[0,5,10]
        for r in subset:
            close(r['prediction'],start*exp(-.2*r['time']),1e-9)


if __name__=='__main__':
    calculations()
    if '--arithmetic' not in sys.argv:
        with TemporaryDirectory() as temp:
            exercises(Path(temp))
    print('Appendix checks passed.')
