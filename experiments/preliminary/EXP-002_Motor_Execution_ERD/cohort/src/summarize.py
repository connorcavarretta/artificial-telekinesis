"""Participant-level effects. No imputation of missing run cells."""
from collections import defaultdict
from analyze import csv, np, OUT, ROOT, HANDS, BANDS, MODES, save

FIELDS="C3 Cz C4 central side decrease_rate side_rate rest movement".split()


def read(name):
    with (OUT/(name+".csv")).open() as f:
        return list(csv.DictReader(f))


def calculate():
    blocks=defaultdict(list)
    for r in read("runs"):
        key=(r["mode"],r["subject"],r["hand"],r["band"])
        blocks[key].append([int(r["n"])]+[float(r[k]) for k in FIELDS])
    people=[]
    for key,block in sorted(blocks.items()):
        if len(block)!=3:
            continue
        x=np.array(block)
        people.append([*key,int(x[:,0].sum()),*x[:,1:].mean(0),
                       sum(x[:,4]<0),sum(x[:,5]>0)])
    save("subjects","mode subject hand band n "+" ".join(FIELDS)+" runs_lower runs_expected",people)
    with (ROOT.parent/"results/summary.csv").open() as f:
        original=list(csv.DictReader(f))
    for r in original:
        if r["scenario"]!="primary":
            continue
        a=blocks["primary","S001",r["hand"],r["band"]]
        v=np.mean(a,0) if r["run"]=="equal_runs" else a[["R03","R07","R11"].index(r["run"])]
        np.testing.assert_allclose(v[1:6],[float(r[k]) for k in "C3 Cz C4 central contrast_pp".split()],atol=.00051)
    rng=np.random.default_rng(20261219)
    summaries=[];joint=[]
    for mode in MODES:
        for band in BANDS:
            sets=[]
            for hand in HANDS:
                sel={r[1]:np.array(r[5:]) for r in people if r[0]==mode and r[2:4]==[hand,band]}
                sets.append(sel)
                if not sel:
                    continue
                a=np.array(list(sel.values()))
                ix=rng.integers(len(a),size=(10000,len(a)))
                for k,field in enumerate(["central","side"],3):
                    v=a[:,k]
                    positive=v<0 if k==3 else v>0
                    ci=np.percentile(np.median(v[ix],axis=1),[2.5,97.5])
                    summaries.append([mode,band,hand,field,len(v),sum(positive),sum(a[:,k+6]==3),
                                      *np.percentile(v,[25,50,75]),*ci,v.mean(),np.median(a[:,k+2])])
            both=sorted(sets[0].keys()&sets[1].keys())
            if both:
                x=np.array([[d[s] for d in sets] for s in both])
                lower=(x[:,:,3]<0).all(1)
                opp=(x[:,:,4]>0).all(1)
                joint.append([mode,band,len(both),lower.sum(),opp.sum(),(lower&opp).sum(),
                              (x[:,:,9]==3).all(1).sum(),(x[:,:,10]==3).all(1).sum(),
                              ((x[:,0,4]>0)&(x[:,1,4]<0)).sum(),
                              ((x[:,0,4]<0)&(x[:,1,4]>0)).sum(),(x[:,:,4]<0).all(1).sum()])
    save("cohort","mode band hand metric n expected stable q25 median q75 low high mean median_trial_rate",summaries)
    save("joint","mode band n lower opposite both lower_all_runs opposite_all_runs C4_both C3_both reversed",joint)


if __name__=="__main__":
    calculate()
