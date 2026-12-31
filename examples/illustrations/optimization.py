"""Chapters 9 and 10. Coupling, merit at each budget and a two-stage fit."""
from draw import *

def structure():
    model=data('oral/model.json')['scientific_model']
    assert [p['id'] for p in model['parameters']]==['CL','V','KA','SD']
    assert model['random_effects'][0]['effects']==['etaCL']
    n=len({r['subject'] for r in data('oral/events.json')['records']})
    assert n==30
    c=Canvas(366,'Joint curvature for five population coordinates and thirty individual deviations')
    c.heading(25,32,'35 coordinates')
    x,y,d=27,53,8
    c.box(x,y,35*d,35*d,'white',GRID)
    for i in range(35):
        for j in range(35):
            if min(i,j)<5 or i==j:
                color=SEA if max(i,j)<5 else CLAY if i==j else BLUE
                c.box(x+i*d+.4,y+j*d+.4,d-.8,d-.8,color,r=1)
    c.box(x+40,y+40,240,240,'none',GRID,1)
    c.heading(342,32,'Terms in the quadratic model')
    for top,color,label,lines in [
        (57,SEA,'Population parameters',('Five coordinates can interact','with one another.')),
        (147,BLUE,'Population and participant',('Each deviation can interact with','all five population coordinates.')),
        (237,CLAY,'Within a participant',('One random effect per person','gives 30 diagonal entries.'))]:
        c.box(342,top,15,15,color,r=2)
        c.text(369,top+14,label,18,INK,'start',True)
        for j,line in enumerate(lines):
            c.text(369,top+39+j*21,line,17,MUTED,'start')
    c.text(342,337,'Blank cells are structural zeros.',17,INK,'start')
    c.save('joint-blocks','optimization')


def gap():
    pairs=data('optimization/results.json')['merit_and_marginal']
    differences=[a-b for a,b in pairs]
    assert len(pairs)==15 and differences[5]==differences[6]
    assert all(v<0 for v in differences[-3:])
    c=Canvas(353,'Last joint merit minus marginal negative log likelihood at the same estimates')
    c.heading(28,33,'Merit minus marginal value')
    c.heading(477,33,'Final three fits')
    c.text(28,59,'All 15 iteration limits',16,MUTED,'start')
    c.text(477,59,'Difference × 1,000',16,MUTED,'start')
    c.line(441,20,441,296,GRID)
    for left,right,lo,hi,first,ticks,mult in [
            (49,412,-.35,7,1,[0,2,4,6],1),
            (528,688,-.62,.04,13,[0,-.2,-.4,-.6],1000)]:
        x=scale(first,15,left+9 if first==1 else left+19,right-9 if first==1 else right-19)
        y=scale(lo,hi,270,81)
        for tick in ticks:
            c.line(left,y(tick),right,y(tick),MUTED if tick==0 else GRID)
            c.text(left-10,y(tick)+5,label(tick),15,MUTED,'end')
        for i in range(first,16):
            v=differences[i-1]*mult
            color=SEA if first==1 else CLAY
            c.line(x(i),y(0),x(i),y(v),color,3)
            c.dot(x(i),y(v),5,color,PAPER,1)
            if i%2 or first==13:
                c.text(x(i),293,i,16,MUTED)
        if first==1:
            c.text((x(6)+x(7))/2,y(differences[5])-13,'6.218',17,INK,bold=True)
            c.box(x(13)-10,y(0)-11,x(15)-x(13)+20,22,'none',CLAY,1.5,5)
    c.text(360,332,'Maximum number of joint iterations',18,INK,bold=True)
    c.save('joint-gap','optimization')


def handover():
    spec=data('optimization/pipeline.json')['stages']
    assert spec[0]['config']['max_iterations']==6 and spec[1]['from']==spec[0]['id']
    merit,marginal=data('optimization/results.json')['merit_and_marginal'][5]
    c=Canvas(308,'Only the declared estimates pass from the joint fit to the marginal fit')
    c.heading(26,35,'Joint step 6')
    c.heading(413,35,'Start of the RTR fit')
    c.box(24,54,672,62,FOAM,r=8)
    c.text(41,80,'Population estimates',18,INK,'start',True)
    c.text(41,102,'CL = 4.153 L/h',17,INK,'start')
    c.arrow([(259,85),(386,85)],SEA,3)
    c.text(413,80,'Recompiled model',18,INK,'start',True)
    c.text(413,102,'CL = 4.153 L/h',17,INK,'start')
    c.text(41,151,'Carried deviations',18,CLAY,'start',True)
    c.text(41,177,f'Merit = {merit:.3f}',17,INK,'start')
    c.text(413,151,'Fresh mode searches',18,SEA,'start',True)
    c.text(413,177,'30 participants',17,INK,'start')
    for x in [157,543]:
        c.arrow([(x,192),(x,221)],MUTED,2)
    for x,line in [(24,'Final evaluation'),(393,'Initial evaluation')]:
        c.box(x,230,303,60,MIST,r=8)
        c.text(x+151,253,line,17,INK,bold=True)
        c.text(x+151,276,f'LaplaceContinuous = {marginal:.3f}',17,BLUE)
    c.text(360,269,'=',26,INK,bold=True)
    c.save('joint-transfer','staged-estimation')
