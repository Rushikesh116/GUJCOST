"""Compare a proposed gait with the saved incumbent. Run one challenge at a time."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from disaster_lab import KINDS, LEVELS, OUT, mj, scene, trial

def paired(args):
    kind,level,seed,current,candidate=args
    model=mj.MjModel.from_xml_string(scene(kind,level,seed))
    return [dict(kind=kind,level=level,seed=seed,controller=name,**trial(model,gait))
            for name,gait in [('current',current),('candidate',candidate)]]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('period',type=float)
    parser.add_argument('stance',type=float)
    parser.add_argument('offset',type=float)
    args=parser.parse_args()
    if not (args.period>0 and 0<args.stance<1): parser.error('period must be positive and stance between 0 and 1')
    record=OUT/'champion.json'
    if record.exists():
        state=json.loads(record.read_text())
    else:
        state={'selected':json.loads((OUT/'posture_selection.json').read_text())['selected'],'history':[]}
    candidate=[args.period,args.stance,args.offset]
    if candidate==state['selected']: parser.error('proposal is already the retained gait')
    index=len(state['history'])
    seeds=range(400+index*3,403+index*3)
    cases=[(k,l,s,state['selected'],candidate) for k in KINDS for l in LEVELS[k] for s in seeds]
    with ProcessPoolExecutor(4) as pool:
        rows=[r for pair in pool.map(paired,cases) for r in pair]
    def measure(name,kind):
        group=[r for r in rows if r['controller']==name and r['kind']==kind]
        return [sum(r['outcome']=='finished' for r in group),sum(r['outcome']=='fell' for r in group)]
    old=[measure('current',k) for k in KINDS]
    new=[measure('candidate',k) for k in KINDS]
    accepted=all(n[0]>=o[0] and n[1]<=o[1] for n,o in zip(new,old)) and new!=old
    path=OUT/f'challenge-{index:03}.csv'
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    state['history'].append(dict(candidate=candidate,previous=state['selected'],accepted=accepted,
                                 current_counts=old,candidate_counts=new,courses=KINDS,file=path.name))
    if accepted: state['selected']=candidate
    temp=record.with_suffix('.tmp')
    temp.write_text(json.dumps(state,indent=2))
    temp.replace(record)
    print(state['history'][-1])
if __name__=='__main__': main()
