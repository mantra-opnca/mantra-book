"""Integrate the P01 joint density directly on a fixed interval (no MANTRA needed)."""
import json, math
from pathlib import Path
obs=[r for r in json.loads((Path(__file__).parents[1]/"oral/events.json").read_text())["records"]
     if r["subject"]=="P01" and r["kind"]=="observation"]
assert len(obs)==6

def negative_log_joint(eta):
    k=4*math.exp(eta)/30
    def prediction(t):
        if k==1:
            return 100/30*t*math.exp(-t)
        return 100/30*(math.exp(-k*t)-math.exp(-t))/(1-k)
    def nll(error,sd):
        return .5*(error/sd)**2+math.log(sd*math.sqrt(2*math.pi))
    return nll(eta,.30)+sum(nll(r["value"]-prediction(r["time"]),.08) for r in obs)

def integrate(limit,n):
    width=2*limit/n
    return -math.log(width*math.fsum(math.exp(-negative_log_joint(-limit+(i+.5)*width))
                                     for i in range(n)))
if __name__=="__main__":
    for limit,steps in [(2,2000),(3,6000)]:
        answer=integrate(limit,steps)
        print(limit,steps,answer)
        assert abs(answer-107.922954)<1e-6
