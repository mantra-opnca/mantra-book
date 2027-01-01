"""Draw the calibration of the two tails and paired quantile errors."""
import sys
from study import HERE, ARMS, read, percentile, quantile, target

sys.path.insert(0,str(HERE.parents[1]/'illustrations'))
from draw import Canvas, scale, series, SEA, CLAY, BLUE, MUTED, INK, GRID

data = read(HERE/'estimates.json')


def legend(c):
    for left,name,col in [(25,'Lognormal',CLAY),(174,'Sinh–arcsinh',SEA)]:
        c.dot(left+5,27,5,col,col)
        c.text(left+20,33,name,17,col,'start',True)


def tails():
    c=Canvas(414,'Proportion below or above each estimated limit in the generating population')
    legend(c)
    c.line(471,27,505,27,INK,1.5,'5 4')
    c.text(517,33,'Exact agreement',17,INK,'start')
    c.text(22,72,'Actual proportion outside (%)',17,INK,'start',True)
    for upper,left,title in [(False,58,'Below the lower limit'),(True,411,'Above the upper limit')]:
        x=scale(0,10,left,left+273)
        y=scale(0,12,344,118)
        c.heading(left,102,title,BLUE)
        for v in (0,3,6,9,12):
            c.line(left,y(v),x(10),y(v),GRID,1)
            c.text(left-12,y(v)+5,v,15,MUTED,'end')
        for v in (0,2.5,5,7.5,10):
            c.text(x(v),368,v,15,MUTED)
        c.line(x(0),y(0),x(10),y(10),INK,1.6,'5 4')
        for arm,color in zip(ARMS,[CLAY,SEA]):
            row=data['original'][arm]
            def observed(p):
                return 100*(1-percentile(quantile(row,1-p/100))) if upper else 100*percentile(quantile(row,p/100))
            c.path([(x(p),y(observed(p))) for p in series(.1,10)],color,3)
            for p in (2.5,5):
                c.dot(x(p),y(observed(p)),6,color)
            assert round(observed(5),1)==([2.1,7.1] if arm=='identity' else [5.8,5.3])[upper]
    c.text(360,399,'Nominal proportion in each tail (%)',18)
    c.save('clearance-tails','random-effects')


def repeats():
    c=Canvas(496,'Errors in clearance percentiles from 20 repeated studies per distribution')
    legend(c)
    c.text(695,33,'Each dot represents one study',16,MUTED,'end')
    for left,design,title in [(83,'fits','Skewed, heavy tails'),(409,'control','Lognormal control')]:
        c.heading(left,77,title,BLUE)
        x=scale(-40,40,left,left+277)
        for v in (-40,-20,0,20,40):
            c.line(x(v),98,x(v),420,INK if not v else GRID,1.5)
            c.text(x(v),444,str(v).replace('-','−'),15,MUTED)
        for i,prob in enumerate((.025,.05,.5,.95,.975)):
            y=130+64*i
            if design=='fits':
                c.text(61,y+6,f'{100*prob:g}%',16,INK,'end',True)
            if i:
                c.line(left,y-32,x(40),y-32,GRID,1)
            for arm,offset,color in zip(ARMS,(-12,12),(CLAY,SEA)):
                ref=target(prob,design)
                errors=[100*(quantile(pair[arm],prob)/ref-1) for pair in data[design].values()]
                assert len(errors)==20 and max(map(abs,errors))<40
                for j,error in enumerate(errors):
                    c.dot(x(error),y+offset+(j-9.5)*.9,2.9,color,'none',0)
    c.text(385,479,'Error in estimated clearance percentile (%)',18)
    c.save('clearance-repeats','random-effects')


if __name__=='__main__':
    tails()
    repeats()
