"""Draw the variance profile and the discrepancy from the chi-square reference."""
import sys
from math import log
from check import chi5, read, here, snapshot, methods

data=read(snapshot)
teal, rust, blue, ink='#00675f','#9b441b','#36529b','#173947'


def chart(file,title,xlabel,xrange,yrange,xticks,yticks,series,lines):
    def x(t):
        return 72+618*(t-xrange[0])/(xrange[1]-xrange[0])
    def y(t):
        return 317-222*(t-yrange[0])/(yrange[1]-yrange[0])

    marks=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="390" viewBox="0 0 720 390">',
           f'<title>{title}</title><rect width="720" height="390" fill="#fbfaf5"/>']
    def text(a,b,label,anchor='start',color=ink):
        marks.append(f'<text x="{a:.2f}" y="{b:.2f}" font-family="sans-serif" font-size="17" text-anchor="{anchor}" fill="{color}">{label}</text>')
    def path(points,color,dash='none',width=2.7):
        points=' '.join(f'{a:.2f},{b:.2f}' for a,b in points)
        marks.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    text(23,29,title)
    text(380,376,xlabel,'middle')
    for tick in xticks:
        text(x(tick),344,f'{tick:g}','middle')
        path([(x(tick),317),(x(tick),323)],ink,width=1)
    for tick in yticks:
        text(60,y(tick)+5,f'{tick:g}','end')
        path([(72,y(tick)),(690,y(tick))],'#c8d6d3' if tick else '#627676',width=1)
    for z,caption,align in lines:
        path([(72,y(z)),(690,y(z))],ink,'3 5',1.6)
        text(363 if align=='middle' else 79,y(z)-7,caption,align)
    for pos,name,color,dash,points in series:
        path([(pos,62),(pos+34,62)],color,dash)
        text(pos+41,68,name,color=color)
        path([(x(a),y(b)) for a,b in points],color,dash)
    marks.append('</svg>')
    out=here.parents[1]/'assets'/(file+'.svg')
    content='\n'.join(marks)+'\n'
    if '--write' in sys.argv:
        out.write_text(content)
    assert out.read_text()==content,file


profile=data['profile']
fit=data['five']
origin=log(fit['point'][4])/2
variance=fit['covariance'][4][4]
points=[(a-origin,b) for a,b in profile['values']]
chart('variance-profile','Increase in negative log likelihood','Change in log SD of individual clearance deviations',
      (-.7,1.1),(0,6),[-.6,-.4,-.2,0,.2,.4,.6,.8,1],range(7),
      [(72,'Nuisance profile',teal,'none',points),
       (337,'Local quadratic approximation',rust,'9 5',[(x,x*x/(2*variance)) for x,_ in points])],
      [(profile['threshold'],'95% threshold','middle')])


def discrepancy(index):
    counts=fit[methods[index]]['counts_by_tenth']
    return [(j/10,chi5(j/10)-n/5000) for j,n in enumerate(counts)]

chart('draw-discrepancy','Reference probability minus observed fraction of draws','Change in objective (dOFV)',
      (0,20),(-.1,.06),range(0,21,2),[-.1,-.08,-.06,-.04,-.02,0,.02,.04,.06],
      [(24,'Observed, affine',blue,'7 4',discrepancy(0)),
       (220,'Observed, corrected',teal,'none',discrepancy(1)),
       (460,'Expected, corrected',rust,'11 4 2 4',discrepancy(3))],
      [((log(100)/10000)**.5,'Allowance','start')])
