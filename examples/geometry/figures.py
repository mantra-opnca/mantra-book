"""Draw the variance profile and empirical dOFV quantiles against a chi-square reference."""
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


def quantile_overlay():
    # Ascending dOFV at j/n, with horizontal steps up to the next rank.
    # Parameterize the continuous reference by dOFV to avoid a numerical inverse.
    x=lambda p: 64+628*p
    y=lambda v: 393-335*v/18
    marks=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="465" viewBox="0 0 720 465">',
           '<title>Ordered dOFV and the chi-square quantiles for five free parameters</title>',
           '<rect width="720" height="465" fill="#fbfaf5"/>',
           '<defs><clipPath id="axes"><rect x="64" y="57" width="629" height="337"/></clipPath></defs>',
           f'<g font-family="sans-serif" font-size="17" fill="{ink}">']
    def label(a,b,value,anchor='start'):
        marks.append(f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anchor}">{value}</text>')
    def line(a,b,c,d,col,width=1,dash='none'):
        marks.append(f'<path d="M{a:.2f} {b:.2f}L{c:.2f} {d:.2f}" fill="none" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    label(22,32,'dOFV')
    label(377,451,'Cumulative probability','middle')
    for i in range(11):
        t=x(i/10)
        line(t,393,t,398,ink)
        label(t,420,f'{i/10:.1f}','middle')
    for i in range(0,19,3):
        line(64,y(i),692,y(i),'#c8d6d3' if i else '#627676')
        label(51,y(i)+5,i,'end')
    line(x(.95),58,x(.95),393,'#81959a',1.3,'2 4')
    label(x(.95),43,'0.95','middle')
    # Keep the two almost coincident affine traces distinguishable in print.
    styles=[(0,'Observed, affine',blue,'none',3.4),
            (2,'Expected, affine','#b78c27','5 5',2.3),
            (1,'Observed, connection',teal,'none',2.9),
            (3,'Expected, connection',rust,'10 3 2 3',2.9),
            (None,'Chi-square (5 df)',ink,'9 6',2.7)]
    marks.append('<g clip-path="url(#axes)">')
    for idx,_,color,dash,width in styles:
        if idx is None:
            path='M'+' L'.join(f'{x(chi5(i/50)):.2f} {y(i/50):.2f}' for i in range(901))
        else:
            values=fit[methods[idx]]['ordered_dofv']
            path=f'M{x(1/len(values)):.2f} {y(values[0]):.2f}'
            for j,v in enumerate(values[1:],2):
                path+=f'H{x(j/len(values)):.2f}V{y(min(18,v)):.2f}'
                if v>=18:
                    break
        marks.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
    marks.append('</g>')
    marks.append('<rect x="76" y="66" width="270" height="154" fill="#fbfaf5"/>')
    for j,(_,name,col,dash,width) in enumerate(styles):
        b=85+j*29
        line(90,b,131,b,col,width,dash)
        label(143,b+6,name)
    marks.append('</g></svg>')
    file=here.parents[1]/'assets'/'draw-quantiles.svg'
    content='\n'.join(marks)+'\n'
    if '--write' in sys.argv:
        file.write_text(content)
    assert content==file.read_text(),file


quantile_overlay()
