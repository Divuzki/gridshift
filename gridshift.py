import argparse
import json
import time
from pathlib import Path
from ortools.sat.python import cp_model

def simulate(data,cap,delay=0):
    jobs=[dict(j) for j in data['jobs']]
    jobs[0]['earliest']+=delay
    prices=data['price_cents_per_kwh']
    def measure(slots,elapsed):
        load=[0]*len(prices)
        for j in jobs:
            start=slots.get(j['id'])
            if start is not None:
                for h in range(start,start+j['duration']):
                    load[h]+=j['kw']
        return dict(starts=slots,cost_cents=sum(k*p for k,p in zip(load,prices)),peak_kw=max(load),
            deadline_misses=len(jobs)-len(slots),seconds=elapsed)
    start=time.perf_counter()
    baseline={}
    load=[0]*len(prices)
    for j in sorted(jobs,key=lambda j:j['earliest']):
        for h in range(j['earliest'],j['deadline']-j['duration']+1):
            if all(load[t]+j['kw']<=cap for t in range(h,h+j['duration'])):
                baseline[j['id']]=h
                for t in range(h,h+j['duration']):
                    load[t]+=j['kw']
                break
    greedy=measure(baseline,time.perf_counter()-start)
    start=time.perf_counter()
    model=cp_model.CpModel()
    intervals=[]
    powers=[]
    costs=[]
    starts={}
    names={}
    for j in jobs:
        latest=j['deadline']-j['duration']
        if latest<j['earliest']:
            return dict(baseline=greedy,conflict=[j['id']+' cannot finish within its release/deadline window'])
        h=model.new_int_var(j['earliest'],latest,j['id'])
        include=model.new_bool_var('require_'+j['id'])
        model.add_assumption(include)
        names[include.index]=j['id']
        intervals.append(model.new_optional_fixed_size_interval_var(h,j['duration'],include,j['id']))
        powers.append(j['kw'])
        values=[sum(prices[t:t+j['duration']])*j['kw'] for t in range(latest+1)]
        cost=model.new_int_var(min(values),max(values),'cost_'+j['id'])
        model.add_element(h,values,cost)
        costs.append(cost)
        starts[j['id']]=h
    model.add_cumulative(intervals,powers,cap)
    model.minimize(sum(costs))
    solver=cp_model.CpSolver()
    solver.parameters.num_search_workers=1
    solver.parameters.max_time_in_seconds=8
    status=solver.solve(model)
    result=dict(baseline=greedy,status=solver.status_name(status))
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        result['optimized']=measure({k:solver.value(v) for k,v in starts.items()},time.perf_counter()-start)
    elif status==cp_model.INFEASIBLE:
        result['conflict']=[j['id'] for j in jobs if j['kw']>cap] or [names[v] for v in solver.sufficient_assumptions_for_infeasibility()]
    return result

def week():
    return json.loads(Path(__file__).with_name('week.json').read_text())

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cap',type=int,default=7)
    p.add_argument('--delay',type=int,default=0)
    a=p.parse_args()
    print(json.dumps(simulate(week(),a.cap,a.delay),indent=2))

