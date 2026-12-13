"""Tune bounded hip-angle corrections from simulated body pitch and heading."""
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from disaster_lab import OUT, KINDS, LEVELS, scene, trial, rank, mj

BASE=(2,.75,-.785)

def sweep_case(args):
    kind,level,seed,stage,gains=args
    m=mj.MjModel.from_xml_string(scene(kind,level,seed))
    return [dict(stage=stage,kind=kind,level=level,seed=seed,pitch=p,yaw=y,
                 **trial(m,BASE+((p,y) if p or y else ()))) for p,y in gains]

def batch(stage,seeds,levels,gains):
    with ProcessPoolExecutor(4) as pool:
        return [row for group in pool.map(sweep_case,[(k,v,s,stage,gains) for k in KINDS for v in levels[k] for s in seeds]) for row in group]

def score(rows,g):
    return rank([r for r in rows if (r['pitch'],r['yaw'])==g])

def main():
    baseline=(0,0)
    gains=[baseline]+[(p,y) for p in (-1,1) for y in (-1,0,1)]
    training=batch('train',(23,47),{k:LEVELS[k][1:3] for k in KINDS},gains)
    candidate=max(gains,key=lambda g: score(training,g))
    validation=batch('validation',(107,149,199),LEVELS,list(dict.fromkeys([baseline,candidate])))
    old,new=score(validation,baseline),score(validation,candidate)
    accept=new[0]>old[0] and new[1]>=old[1]
    report={'baseline':BASE,'challenger_gains':candidate,'validation_baseline':old,'validation_challenger':new,'accepted':accept,'selected':BASE+(candidate if accept else ())}
    (OUT/'posture_selection.json').write_text(json.dumps(report,indent=2))
    with (OUT/'posture.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=training[0]);w.writeheader();w.writerows(training+validation)
    print(report)
if __name__=='__main__': main()
