"""Rebuild the analytical illustrations from the deposited estimates and observations."""
from study import *
from html import escape

teal, amber, ink = '#006d69','#a14e1f','#173947'
assets = here.parents[1]/'assets'


def label(x,y,s,anchor='middle',color=ink):
    return f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-family="sans-serif" font-size="17" text-anchor="{anchor}">{escape(str(s))}</text>'


def line(x,y,a,b,color,width=1):
    return f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{a:.2f}" y2="{b:.2f}" stroke="{color}" stroke-width="{width}"/>'


def graph(name,title,xlabel,xt,yt,sets):
    x=lambda v: 67+585*(v-xt[0])/(xt[-1]-xt[0])
    y=lambda v: 313-232*(v-yt[0])/(yt[-1]-yt[0])
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="390" viewBox="0 0 700 390">',
         f'<title>{escape(title)}</title>', '<rect width="700" height="390" fill="#fbfaf5"/>',
         label(22,27,title,'start'),label(355,375,xlabel)]
    for value in xt:
        svg += [label(x(value),341,value),line(x(value),313,x(value),319,ink)]
    for value in yt:
        svg += [label(53,y(value)+6,value,'end'),line(63,y(value),652,y(value),'#c6d5d1')]
    for i,(caption,points) in enumerate(sets):
        color=[teal,amber,ink][i]
        left=67+i*(580/len(sets))
        dash=['none','9 5','2 4'][i]
        key=f'stroke="{color}" stroke-width="3" stroke-dasharray="{dash}" fill="none"'
        svg += [f'<path d="M{left} 54h34" {key}/>',label(left+42,60,caption,'start',color)]
        path=' '.join(f'{x(a):.2f},{y(b):.2f}' for a,b in points)
        svg.append(f'<polyline points="{path}" {key}/>')
    svg.append('</svg>')
    doc='\n'.join(svg)+'\n'
    path=assets/(name+'.svg')
    if '--write' in sys.argv:
        path.write_text(doc)
    else:
        assert path.read_text()==doc,name


sample=[j/20 for j in range(241)]
d=load(here/'points.json')
p=d['parameters']
normal=distribution(normal_grid(p),p)
conditional,_=update(normal,{t:profiles['P25'][t] for t in times[:4]},p['SD'])
graph('balance','Amount of drug (mg)','Time after the dose (h)',[0,2,4,6,8,10,12],[0,25,50,75,100],[
    ('Depot',[(t,100*exp(-1.4*t)) for t in sample]),
    ('Central',[(t,25*curve(t,5,25,1.4)) for t in sample]),
    ('Eliminated',[(t,100-100*exp(-1.4*t)-25*curve(t,5,25,1.4)) for t in sample])])
graph('individual','Density of clearance (per L/h)','Clearance (L/h)',[2,3,4,5,6,7,8,9],[0,.5,1,1.5,2,2.5,3],
      [(title,[(c,w/(.01*p['omega']*c)) for c,w,_ in dist if 2<=c<=9])
       for title,dist in [('Population',normal),('P25 through 4 h',conditional)]])
graph('predictive-density','Density of the 8-hour measurement (per mg/L)','Concentration (mg/L)',[0,.4,.8,1.2,1.6,2],[0,2,4,6,8],
      [(title,[(j/100,fsum(w*exp(-.5*((j/100-m[8])/p['SD'])**2) for c,w,m in dist)/(sqrt(2*pi)*p['SD']))
               for j in range(201)]) for title,dist in [('Dose only',normal),('Four measurements',conditional)]])
def sens(t,j):
    par=[p[k] for k in ['CL','V','KA']]
    def pred(h):
        arg=par.copy()
        arg[j]*=exp(h)
        return curve(t,*arg)
    return (pred(.0001)-pred(-.0001))/.0002
graph('sensitivity','Change in concentration per unit change in log parameter (mg/L)','Time after the dose (h)',
      [0,2,4,6,8,10,12],[-3,-2,-1,0,1,2],[(title,[(t,sens(t,i)) for t in sample])
      for i,title in enumerate(['Clearance','Volume','Absorption'])])
def cumulative(support,cl):
    x=sorted((cl*exp(a),w) for a,w in support)
    points=[(2,0)]
    total=0
    for v,w in x:
        points.append((v,total))
        total+=w
        points.append((v,total))
    return points+[(9,total)]
graph('distributions','Cumulative probability','Clearance (L/h)',[2,3,4,5,6,7,8,9],[0,.25,.5,.75,1],
      [('Training, discrete',cumulative(d['adapted'],p['CL'])),
       ('Training, Gaussian log clearance',[(x/100,.5*(1+__import__('math').erf(log(x/100/p['CL'])/p['omega']/sqrt(2)))) for x in range(200,901)])])
graph('occupancy','Fraction of receptors occupied','Time (min)',[0,2,4,6,8,10,12],[0,.1,.2,.3,.4,.5],
      [('Slow binding',[(t,.5*(1-exp(-.4*t))) for t in sample]),
       ('Fast binding',[(t,.5*(1-exp(-4*t))) for t in sample])])
graph('interval-area','Cumulative area (mg h/L)','Time after the first dose (h)',[0,4,8,12,16,20,24],[0,5,10,15,20,25],
      [(title,[(j/20,sum(d/4*(1-exp(-4/30*(j/20-t))-(4/30)*(1-exp(-(j/20-t))))/(1-4/30)
                 for t,d in doses if t<=j/20)) for j in range(481)])
       for title,doses in [('100 mg at 0 h',[(0,100)]),('50 mg at 0 and 12 h',[(0,50),(12,50)])]])
