"""Replay the forecasts with stored points in CI and compare to fresh fits when available."""
from study import *
from math import isclose
from tempfile import TemporaryDirectory


def near(x,y,tol=.00001):
    assert isclose(x,y,abs_tol=tol), (x,y)


def check(data):
    p=data['parameters']
    assert len(data['adapted'])==12 and len(data['original'])==11
    for support in (data['adapted'],data['original']):
        near(sum(w for a,w in support),1,1e-8)
    prior=distribution(data['original'],dict(CL=4,V=30,KA=1))
    near(sum(c*w for c,w,_ in prior),4.820158)
    index=min(range(len(prior)),key=lambda j:abs(prior[j][0]-4.16))
    near(prior[index][1],.251008)
    rsum=0
    for i in people:
        post,ll=update(prior,profiles[i],.08)
        rsum+=post[index][1]
        if i=='P01':
            near(ll,-107.249708)
            near(post[index][1],.968377)
    near(rsum,7.53025,.00002)
    near(100/30*(1-exp(-.5)),1.311564)
    near(log(profiles['P01'][8]/profiles['P01'][12])*25/4,4.37753)
    for t in times:
        near(curve(t,5,25,1.4),curve(t,5,25*.2/1.4,.2),1e-10)
    for n in [800,1600,3200]:
        points=normal_grid(p,n)
        rows=evaluate(points,p,times[:4])
        rms,score=losses(rows)
        near(rms,.060798)
        near(score,1.342356)
        near(sum(y-m for _,y,m,*_ in rows)/6,.002811)
        for j,(m,s) in enumerate([(.944673,.289253),(.902667,.267315),(1.266091,.209359),
                                  (1.061033,.107112),(1.128321,.075906)]):
            r=evaluate(points,p,times[:j])[0]
            near(r[2],m)
            near(r[3],s)
        near(losses(evaluate(points,p,(4,)))[0],.06953)
        near(losses(evaluate(points,p,(*times[:4],12)))[0],.057826)
    rms,score=losses(evaluate(data['adapted'],p,times[:4]))
    near(rms,.072368)
    near(score,.975719)


check(load(here/'points.json'))
if '--arithmetic' not in sys.argv:
    with TemporaryDirectory() as folder:
        path=Path(folder)/'study'
        check(run(path))
        for name,score,eight in [('fixed',-107.249708,1.7747),('mobile',-88.652262,1.64647)]:
            f=load(path/(name+'.json'))['subjects'][0]
            near(f['log_score'],score)
            near(f['updates'][4]['records'][0]['predictive_mean'],eight)
        for name,count in [('original',744),('adapted',828)]:
            assert load(path/(name+'.json'))['payload']['result']['evaluated_points']==count
print('Checked point weights, conditional densities and six withheld forecasts.')

# Chapter 7. Compare conditional curvature with a numerical derivative.
sys.path.insert(0,str(here.parent/'estimation'))
from integrate import negative_log_joint as Q
mode=.030048587
h=1e-5
curvature=(Q(mode+h)+Q(mode-h)-2*Q(mode))/h**2
near(curvature,661.22,.01)
for offset,delta in zip(range(-3,4),[4.4555,1.9879,.4986,0,.5011,2.0075,4.5216]):
    near(Q(mode+offset/sqrt(curvature))-Q(mode),delta,.0001)

# Chapter 22. A shared random effect induces covariance between arm means.
base=dict(CL=4,V=30,KA=1,SD=.08,omega=.3)
dist=distribution(normal_grid(base),base)
m4,s4=predict(dist,4,.08)
m8,s8=predict(dist,8,.08)
cov=fsum(w*(mu[4]-m4)*(mu[8]-m8) for _,w,mu in dist)
near(cov,.09008336)
near(sqrt((s4*s4+s8*s8-2*cov)/30),.026873)

# Chapter 24. Three times and three log coordinates give a square sensitivity matrix.
def criterion(schedule):
    jac=[]
    for t in schedule:
        row=[]
        for j in range(3):
            def f(offset):
                arg=[4,30,1]
                arg[j]*=exp(offset)
                return curve(t,*arg)
            row.append((f(h)-f(-h))/(2*h))
        jac.append(row)
    a,b,c=jac
    determinant=fsum(a[j]*(b[(j+1)%3]*c[(j+2)%3]-b[(j+2)%3]*c[(j+1)%3]) for j in range(3))
    return 3*log(30/.08**2)+2*log(abs(determinant))


for timeset,value in [((.858,3.532,11.789),26.728758),((1,3.5,12),26.699507),
                      ((1,4,12),26.679277),((.5,4,12),26.404629),((2,4,12),25.684992)]:
    near(criterion(timeset),value)
print('Verified the conditional mode calculation, repeated means and five sampling schedules.')
