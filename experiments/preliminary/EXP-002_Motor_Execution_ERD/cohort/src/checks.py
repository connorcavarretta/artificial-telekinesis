"""Paired log sensitivity and all-subject protocol comparison."""
from analyze import OUT, ROOT, np, SUB, HANDS, BANDS, RUNS, CENTRAL, save, hashlib
from summarize import read


def unchanged():
    files=(OUT/"original.sha256").read_text().splitlines()
    for line in files:
        digest,name=line.split("  ",1)
        path=ROOT.parent/name.replace(chr(92),"/")
        assert hashlib.sha256(path.read_bytes()).hexdigest().upper()==digest,name
    print("Original files verified",len(files))


def main():
    unchanged()
    pairs=read("pairs")
    with np.load(OUT/"power.npz") as z:
        x=z["values"][:,:,:,[z["channels"].tolist().index(c) for c in CENTRAL]]
    assert len(pairs)==len(x)==4927
    keys=np.array([r["subject"]+r["run"]+r["hand"] for r in pairs])
    results=[]
    reference={(r["subject"],r["hand"],r["band"],r["mode"]):r for r in read("subjects")}
    for s in SUB:
        for h,hand in enumerate(HANDS):
            runs=[x[keys==s+r+hand] for r in RUNS]
            for mode,i,j in [("primary",0,2),("short",3,4)]:
                if (s,hand,"mu",mode) not in reference:
                    continue
                for metric in ["percentage","dB"]:
                    v=[]
                    for data in runs:
                        ratio=data[:,j]/data[:,i]
                        v.append((100*(ratio-1) if metric=="percentage" else 10*np.log10(ratio)).mean(0))
                    a=np.mean(v,0)
                    for k,b in enumerate(BANDS):
                        center=a[k].mean()
                        side=(a[k,0]-a[k,2])*(1-2*h)
                        if metric=="percentage":
                            r=reference[s,hand,b,mode]
                            np.testing.assert_allclose([center,side],[float(r["central"]),float(r["side"])],atol=1e-9)
                        results.append([s,hand,b,mode,metric,center,side])
    save("paired","subject hand band mode metric central side",results)
    records=[]
    for group,excluded in [("all",[]),("matched",["S088","S092"]),("160Hz",["S088","S092","S100"])]:
        for mode in ["primary","short"]:
            for metric in ["percentage","dB"]:
                for b in BANDS:
                    a=np.array([[r[5:] for r in results if r[0] not in excluded and r[1:5]==[hand,b,mode,metric]] for hand in HANDS])
                    m=np.median(a[:,:,0],axis=1)
                    counts=(a[:,:,0]<0).sum(1)
                    records.append([group,mode,metric,b,a.shape[1],*m,*counts,
                                    sum((a[:,:,0]<0).all(0)),sum((a[:,:,1]>0).all(0))])
    save("comparison","sample mode metric band n median_left median_right left_lower right_lower lower_both side_both",records)


if __name__=="__main__":
    main()
