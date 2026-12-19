"""Reproduce EXP-002 and a shared short-reference sensitivity analysis."""
import os
import csv
import hashlib
from pathlib import Path
import numpy as np
os.environ.setdefault("MNE_DONTWRITE_HOME","true")
os.environ.setdefault("MNE_LOGGING_LEVEL","ERROR")
import mne

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results"
RUNS=["R03","R07","R11"]
HANDS=["left","right"]
BANDS=["mu","beta"]
SUB=[f"S{i:03}" for i in range(1,110)]
MODES=["primary","shifted","screen","short","strict"]
CENTRAL=["C3","CZ","C4"]


def save(name,fields,rows):
    with (OUT/(name+".csv")).open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)


def spectrum(x,fs):
    # Project out a straight line per segment before periodic Hann taper.
    t=np.arange(fs)-(fs-1)/2
    h=np.hanning(fs+1)[:-1]
    slope=(x*t).sum(-1,keepdims=True)/(t@t)
    y=(x-x.mean(-1,keepdims=True)-slope*t)*h
    return abs(np.fft.rfft(y))**2*(2/(fs*(h@h)))


def block(x,cues,fs,start,n):
    slices=np.array([round((start+k/10)*fs) for k in range(n)])
    ix=cues[:,None,None]+slices[None,:,None]+np.arange(fs)
    p=spectrum(x[:,ix],fs).mean(2).transpose(1,0,2)
    bands=np.stack([p[...,8:13].sum(-1),p[...,13:31].sum(-1)],1)
    span=np.ptp(x[:,cues[:,None]+np.arange(slices[0],slices[-1]+fs)],axis=-1).T
    high=p[...,35:56].sum(-1)
    bad=np.zeros_like(span,bool)
    for v in (span,high):
        med=np.median(v,axis=0)
        mad=np.median(abs(v-med),axis=0)
        bad|=(mad==0)|(v>med+3*1.4826*mad)
    return bands,bad


def read(s,r):
    path=ROOT.parents[3]/"eegdata"/s/(s+r+".edf")
    raw=mne.io.read_raw_edf(path,preload=True,verbose="ERROR")
    fs=int(raw.info["sfreq"])
    names=[c.upper().rstrip(".") for c in raw.ch_names]
    x=raw.get_data(units="uV")
    a=raw.annotations
    labels=a.description[1::2]
    assert len(names)==len(set(names))==64 and fs in (128,160) and np.isfinite(x).all()
    assert (a.description[::2]=="T0").all() and set(labels)=={"T1","T2"}
    assert len(a)==2*len(labels) and min(a.duration[1::2])>=3.99
    cue=np.rint(a.onset[1::2]*fs).astype(int)
    rests=(cue-np.rint(a.onset[::2]*fs))/fs
    gap=abs(a.onset[:-1]+a.duration[:-1]-a.onset[1:]).max()
    assert gap<.11 and min(rests)>=1.3 and cue[-1]+4*fs<=x.shape[1]
    full=min(rests)>=3
    assert full==(s not in ("S088","S092"))
    audit=[s,r,fs,len(labels),sum(labels=="T1"),sum(labels=="T2"),round(min(rests),4),
           round(gap,4),int(full),hashlib.sha256(path.read_bytes()).hexdigest()]
    return x,fs,names,labels,cue,audit


def main():
    runs=[]; ledger=[]; audit=[]; maps=[]; tfr=[]; power=[]; qc=[]
    for s in SUB:
        for r in RUNS:
            x,fs,names,labels,cues,meta=read(s,r)
            audit.append(meta)
            if not runs:
                channels=names
            assert channels==names
            ci=[names.index(c) for c in CENTRAL]
            full=bool(meta[-2])
            a,_=block(x,cues,fs,-1.3,3)
            b,_=block(x,cues,fs,1.4,3)
            if full:
                base,bf=block(x,cues,fs,-3,11)
                alt,_=block(x,cues,fs,-2.5,11)
                move,mf=block(x,cues,fs,1,11)
                starts=np.rint(np.arange(-30,31)*fs/10).astype(int)
                ix=cues[:,None,None]+starts[None,:,None]+np.arange(fs)
                spec=spectrum(x[ci][:,ix],fs)[...,4:41].transpose(1,0,3,2)
                db=10*np.log10(np.maximum(spec,1e-30))
                db-=db[...,:11].mean(-1,keepdims=True)
            else:
                base=alt=move=np.full_like(a,np.nan)
                bf=mf=np.zeros_like(a[:,0],bool)
            bad=(bf|mf)
            central=bad[:,ci].any(1)
            valid=np.ones(len(cues),bool)
            for i,(cue,l) in enumerate(zip(cues,labels)):
                ledger.append([s,r,i+1,HANDS[int(l=="T2")],cue,int(full),
                               int(central[i]) if full else "",int(bad[i].sum()) if full else ""])
            power.append(np.stack([base,alt,move,a,b],1))
            qc.append(np.stack([bf,mf],1))
            for hi,hand in enumerate(HANDS):
                group=labels==f"T{hi+1}"
                if full:
                    tfr.append(db[group].mean(0))
                else:
                    tfr.append(np.full((3,37,61),np.nan))
                for mode,ref,task,ok in zip(MODES,[base,alt,base,a,base],[move,move,move,b,move],
                                             [valid,valid,~central,valid,~bad.any(1)]):
                    if mode!="short" and not full:
                        continue
                    take=group&ok
                    if not take.any():
                        continue
                    assert np.all(ref[take]>0) and np.all(task[take]>0),(s,r,mode)
                    d=100*(task[take]/ref[take]-1)
                    if mode=="primary":
                        maps.append(d.mean(0))
                    for j,band in enumerate(BANDS):
                        y=d[:,j][:,ci]
                        c=y.mean(1)
                        side=(y[:,0]-y[:,2])*(1-2*hi)
                        runs.append([s,r,hand,band,mode,len(c),*y.mean(0),c.mean(),
                                     side.mean(),(c<0).mean(),(side>0).mean(),
                                     ref[take,j][:,ci].mean(),task[take,j][:,ci].mean()])
        if int(s[1:])%10==0:
            print(s,flush=True)
    save("recordings","subject run hz pairs left right min_rest_s max_boundary_gap_s full sha256",audit)
    save("pairs","subject run pair hand cue_sample full central_flag flagged_sites",ledger)
    save("runs","subject run hand band mode n C3 Cz C4 central side decrease_rate side_rate rest movement",runs)
    np.savez_compressed(OUT/"power.npz",channels=channels,values=np.concatenate(power),flags=np.concatenate(qc))
    np.savez_compressed(OUT/"patterns.npz",channels=channels,
                        scalp=np.array(maps).reshape(-1,3,2,2,64),
                        db=np.array(tfr).reshape(109,3,2,3,37,61))


if __name__=="__main__":
    main()
