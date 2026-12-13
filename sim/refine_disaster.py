"""Refine around the incumbent and compare on fresh seeds before promotion."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from disaster_lab import OUT, KINDS, LEVELS, scene, trial, rank, mj

def compare_one(args):
    kind,level,seed,gaits,stage = args
    model = mj.MjModel.from_xml_string(scene(kind,level,seed))
    return [dict(stage=stage,kind=kind,level=level,seed=seed,period=g[0],stance=g[1],offset=g[2],
                 **trial(model,g)) for g in gaits]

def compare(cases,gaits,stage):
    with ProcessPoolExecutor(4) as pool:
        return [r for group in pool.map(compare_one,[(k,l,s,gaits,stage) for k,l,s in cases]) for r in group]

def summary(rows,g):
    return rank([r for r in rows if (r['period'],r['stance'],r['offset']) == g])

def main():
    base=(2,.75,-.785)
    candidates=[base]+[(p,s,o) for p in (1.7,2.1,2.4) for s in (.65,.76) for o in (-.55,-1.05)]
    train=[(k,l,s) for k in KINDS for l in LEVELS[k][1:3] for s in (13,19)]
    training=compare(train,candidates,'refine')
    winner=max(candidates,key=lambda g: summary(training,g))
    pair=list(dict.fromkeys([base,winner]))
    cases=[(k,l,s) for k in KINDS for l in LEVELS[k] for s in (101,137,181)]
    validation=compare(cases,pair,'validation')
    old,new=summary(validation,base),summary(validation,winner)
    promoted=new[0]>old[0] and new[1]>=old[1]
    selected=winner if promoted else base
    rows=training+validation
    with (OUT/'refinement.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    report={'baseline':base,'challenger':winner,'training_baseline':summary(training,base),'training_challenger':summary(training,winner),'validation_baseline':old,'validation_challenger':new,'selected':selected,'promoted':promoted}
    (OUT/'refined_selection.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__': main()
