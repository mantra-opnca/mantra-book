"""Information flow, study structure and denominators."""
from draw import *
from statistics import mean


def states():
    p=.2*.8/(.2*.8+.8*.1)
    q=p*.7+(1-p)*.1
    next_state=q*.8/(q*.8+(1-q)*.1)
    a,b=.7*.8+.3*.1,.1*.8+.9*.1
    revised=p*a/(p*a+(1-p)*b)
    c=Canvas(340,'Symptom probability after one and two positive assessments')
    for x,title in [(137,'Visit 1'),(581,'Visit 2')]:
        c.text(x,35,title,20,INK,bold=True)
    c.line(40,50,680,50)
    c.node(137,105,211,'After one positive',f'Filtered   {p:.3f}')
    c.node(581,105,211,'Before assessment',f'Predicted   {q:.3f}',MIST)
    c.arrow([(243,105),(473,105)],SEA)
    c.text(358,91,'State transition',17,SEA)
    c.arrow([(581,137),(581,237)],BLUE)
    c.text(561,182,'Second',17,BLUE,'end')
    c.text(561,204,'positive',17,BLUE,'end')
    c.node(581,270,211,'At visit 2',f'Filtered   {next_state:.3f}',MIST)
    c.node(137,270,211,'Back at visit 1',f'Smoothed   {revised:.3f}',SAND)
    c.arrow([(475,270),(245,270)],CLAY,2.6,'6 4')
    c.text(359,253,'Use both results',17,CLAY)
    c.line(137,136,137,238,MUTED,1.8,'2 5')
    c.box(51,164,172,45,PAPER)
    c.text(137,181,'Same state,',17,MUTED)
    c.text(137,203,'more evidence',17,MUTED)
    c.save('two-assessments','joint-models')


def studies():
    # One marker per scored record. The three arms share a single study effect.
    records=data('aggregate/events.json')['records']
    c=Canvas(394,'Two reporting formats contribute to a common dose-response model')
    for x,key,title,col in [(183,'S0','S0    Individual data',SEA),(536,'S1','S1    Arm means',BLUE)]:
        c.text(x,34,title,19,col,bold=True)
        for i,dose in enumerate([0,20,160]):
            rows=[r for r in records if r['subject'].startswith(f'{key}A{i}') and
                  r['kind'] in ('observation','aggregate_observation')]
            u=x+(i-1)*107
            c.text(u,72,str(dose)+' mg',16,INK)
            if key=='S0':
                assert len(rows)==8 and all(r['kind']=='observation' for r in rows)
                for j in range(8):
                    c.dot(u-27+j%4*18,100+j//4*21,6.5,col,col,1)
            else:
                assert len(rows)==1 and rows[0]['statistics']['n']==8
                c.box(u-40,89,80,43,MIST,col,r=6)
                c.text(u,117,f"{rows[0]['value']:.2f}",18,col,bold=True)
            c.line(u,140,u,160,col,2)
            c.dot(u,161,4,PAPER,col,2)
        c.line(x-107,161,x+107,161,col,2)
        c.arrow([(x,161),(x,194)],col)
        c.node(x,228,297,'One study effect', '24 individual responses' if key=='S0' else
               '3 means, 8 people per arm',FOAM if key=='S0' else MIST)
        c.path([(x,260),(x,288),(360,288)],col,2.5)
    c.arrow([(360,288),(360,310)])
    c.line(360,15,360,265)
    c.dot(360,288,5,GOLD,INK)
    c.node(360,344,448,'Combined likelihood','Common dose-response parameters',INK)
    c.save('study-contributions','aggregate-data')


def pairing():
    sys.path.insert(0,str(EX/'aggregate'))
    from contrast import exchange
    original=data('aggregate/events.json')
    c=Canvas(320,'Exchanging the responses of two participants in S0')
    for offset,events,title,col in [(0,original,'Recorded',SEA),(348,exchange(original),'Exchanged',CLAY)]:
        x,y=scale(47,83,offset+57,offset+343),scale(8,34,242,60)
        records=[r for r in events['records'] if r['subject'].startswith('S0A1')]
        weights={r['subject']:r['value'] for r in records if r.get('covariate')=='WT'}
        values={r['subject']:r['value'] for r in records if r['kind']=='observation'}
        assert len(values)==len(weights)==8
        level=mean(values.values())
        assert round(level,2)==21.49
        c.heading(offset+54,33,title,col)
        for t in (10,20,30):
            c.line(x(47),y(t),x(83),y(t))
            c.text(x(47)-9,y(t)+6,t,16,MUTED,'end')
        c.line(x(47),y(level),x(83),y(level),INK,1.6,'6 5')
        for t in (50,60,70,80):
            c.text(x(t),267,t,16)
        for key,w in weights.items():
            h=y(values[key])
            if key[-1] in '14':
                c.line(x(w),h,x(w),242,col,1.7,'3 4')
                c.path([(x(w),h-9),(x(w)+9,h),(x(w),h+9),(x(w)-9,h),(x(w),h-9)],
                       col,2,fill=GOLD)
            else:
                c.dot(x(w),h,5.5,MUTED,PAPER,1)
    c.text(360,301,'Weight (kg)',18)
    for x in (341,689):
        c.text(x,33,'Response',16,MUTED,'end')
    c.save('exchange-pairs','aggregate-data')


def intervention():
    c=Canvas(321,'Changing the exposure assignment in the second interval')
    for i in range(2):
        y=86+i*156
        c.heading(26,y-54,['Observed dosing','Exposure intervention'][i],SEA if not i else BLUE)
        c.node(100,y,157,'Exposure 1',('Set to e' if i else 'Observed'),MIST)
        c.node(305,y,162,'Biomarker','Start of week 2',FOAM)
        c.node(590,y,207,'Exposure 2',('Set to e' if i else 'Affected by dosing'),MIST)
        c.arrow([(180,y),(222,y)],SEA)
        if i==0:
            c.arrow([(388,y),(484,y)],CLAY)
        else:
            c.text(437,y+5,'Fixed',16,BLUE,bold=True)
        c.line(305,y+32,305,y+54,INK,2)
        c.arrow([(305,y+54),(378,y+54)],INK,2)
        c.line(590,y+32,590,y+54,INK,2)
        c.arrow([(590,y+54),(546,y+54)],INK,2)
        c.text(461,y+60,'Week 2 event',17,INK,bold=True)
    c.line(24,162,695,162)
    c.save('exposure-paths','causal-inference')


def decisions():
    sys.path.insert(0,str(EX/'investigations'))
    from evidence import cells
    _,positive,unqualified,failed,analysed=cells[1]
    assert analysed+unqualified+failed==500 and failed==1
    c=Canvas(335,'All 500 SIR outcomes at a generating ratio of 0.90')
    c.heading(24,34,'500 simulated studies')
    # 25 columns of 20 studies. Use different marks even in monochrome.
    def mark(k,x,y):
        if k==0:
            c.dot(x,y,4.6,SEA,SEA,1)
        elif k==1:
            c.dot(x,y,4.1,PAPER,BLUE,1.9)
        elif k==2:
            c.box(x-5,y-5,10,10,GOLD,INK,1.2)
        else:
            c.line(x-3.5,y-3.5,x+3.5,y+3.5,CLAY,2.1)
            c.line(x+3.5,y-3.5,x-3.5,y+3.5,CLAY,2.1)
    groups=[(positive,'Positive decision'),(analysed-positive,'Other completed'),
            (failed,'Uncertainty failed'),(unqualified,'Unqualified')]
    index=0
    for k,(count,title) in enumerate(groups):
        y=74+k*40
        mark(k,388,y)
        c.text(439,y+6,count,18,INK,'end',True)
        c.text(453,y+6,title,17,INK,'start')
        for _ in range(count):
            mark(k,30+index//20*13,60+index%20*13)
            index+=1
    c.line(370,223,684,223)
    for y,denom,label_ in [(255,500,'All studies'),(293,500-unqualified,'After exclusions')]:
        c.text(377,y,label_,17,INK,'start')
        c.text(684,y,f'{positive}/{denom} = {positive/denom:.3f}',18,SEA,'end',True)
    c.save('decision-counts','bioequivalence')


def project():
    c=Canvas(369,'Following a reported estimate back to the originating fit')
    c.heading(25,31,'Data view')
    c.heading(234,31,'Clearance (L/h)')
    c.heading(508,31,'Use in report')
    c.node(101,83,164,'Received','1,000 mg',SAND)
    c.node(101,234,164,'Corrected','100 mg',FOAM)
    c.arrow([(101,115),(101,200)],CLAY)
    c.text(111,161,'P01',17,CLAY,'start')
    c.node(341,83,215,'5.992 L/h','Original fit',SAND)
    c.node(592,83,207,'Outside ranking',fill=SAND)
    c.arrow([(184,83),(232,83)])
    c.arrow([(450,83),(487,83)])
    for y,title in [(157,'Start 4  →  5.054'),(218,'Start 5  →  5.054'),
                    (279,'One iteration'),(340,'Refused request')]:
        c.arrow([(185,234),(207,234),(207,y),(230,y)],SEA,2)
        c.node(341,y,215,title,fill=FOAM if y==157 else MIST)
    c.node(592,157,207,'Selected fit',fill=INK)
    c.arrow([(450,157),(487,157)],SEA,3)
    for y,title in [(218,'Alternate start'),(279,'Stopped early'),(340,'No estimate')]:
        c.text(592,y+6,title,17,MUTED)
    c.save('project-lineage','projects')


def remote():
    c=Canvas(336,'Reconciling a remote submission after a lost acknowledgement')
    for x,title in [(129,'Local project'),(589,'Remote manager')]:
        c.node(x,39,211,title,fill=INK)
        c.line(x,62,x,309,MUTED,2)
    for i,(title,forward) in enumerate([('Submit the job',True),('Acknowledgment lost',False),
                                        ('Look up the original job',True),('Synchronize status',False),
                                        ('Retrieve files after completion',False)]):
        a,b=(129,589) if forward else (589,129)
        y=101+51*i
        color=CLAY if i==1 else SEA if forward else BLUE
        if i==1:
            c.line(589,y,254,y,color,2.5,'6 5')
            c.line(248,y-6,260,y+6,color,3)
            c.line(260,y-6,248,y+6,color,3)
        else:
            c.arrow([(a,y),(b,y)],color)
        c.dot(a,y,4,color,color)
        c.text(359,y-11,title,17,color,bold=True)
    c.save('remote-job','execution')
