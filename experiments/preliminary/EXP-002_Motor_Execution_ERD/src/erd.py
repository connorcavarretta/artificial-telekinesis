"""Trial-level percent change and screening, with equal weight for each run."""
import csv
import os
os.environ.setdefault("MNE_DONTWRITE_HOME", "true")
os.environ.setdefault("MNE_LOGGING_LEVEL", "ERROR")
import mne
import numpy as np
from matplotlib.figure import Figure
from baseline import CFG, FS, OUT, ROOT, WINDOWS, powers

RUNS = sorted(CFG["counts"])
BANDS = ["mu","beta"]
HANDS = ["left","right"]
FIG = OUT/"figures"


def save(name, fields, rows):
    with (OUT/(name+".csv")).open("w",newline="") as f:
        w = csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)


def measure(y):
    power = powers(y)
    span = np.ptp(y,axis=-1)
    flags = []
    for v in (span,power["high"]):
        median = np.median(v,axis=0)
        mad = np.median(abs(v-median),axis=0)
        flags.append((v>median+3*1.4826*mad)|(mad==0))
    return np.stack([power[b] for b in BANDS],axis=1), span, power["high"], *flags


def main():
    records, quality, data, masks = [], [], [], []
    for run in RUNS:
        with np.load(ROOT/"data"/f"{CFG['subject']}{run}.npz") as z:
            names = z["channels"].tolist()
            rest = z["rest_uV"]
            move = z["movement_uV"]
            records.extend((run,i+1,HANDS[int(l=="T2")]) for i,l in enumerate(z["movement_labels"]))
        parts = {k:rest[...,round(a*FS):round(b*FS)] for k,(a,b) in WINDOWS.items()}
        parts["movement"] = move[...,FS:3*FS]
        values, flags = [], []
        for key,y in parts.items():
            val, span, high, fr, fh = measure(y)
            assert np.all(np.isfinite(val)&(val>0))
            values.append(val)
            flags.append(fr|fh)
            for i,j in np.ndindex(span.shape):
                quality.append([run,i+1,key,names[j],span[i,j],high[i,j],int(fr[i,j]),int(fh[i,j])])
        data.append(np.stack(values,axis=1))
        masks.append(np.stack(flags,axis=1))
    save("screening","run pair window site range_uV high_uV2 flag_range flag_high",quality)
    x = np.concatenate(data)
    flag = np.concatenate(masks)
    primary, shifted, movement = x.transpose(1,0,2,3)
    erd = 100*(movement/primary-1)
    alt = 100*(movement/shifted-1)
    def idx(s):
        return [names.index(n) for n in s.split()]
    central = idx("C3 CZ C4")
    regions = [central,idx("O1 OZ O2"),idx("FP1 FPZ FP2"),idx("T7 T8")]
    bad = flag[:,[0,2]].any(1)
    reject = bad[:,central].any(1)
    runs, pairs, hands = map(np.array,zip(*records))
    with np.load(OUT/"spectra.npz") as z:
        t = z["time_s"]
        np.testing.assert_equal(z["runs"],runs)
        np.testing.assert_equal(z["pairs"],pairs)
        for j,band in enumerate(BANDS):
            lo,hi = CFG["bins_hz_inclusive"][band]
            v = z["psd_uV2_per_Hz"][:,:,lo-4:hi-3].sum(2)
            for k,(a,b) in enumerate([*WINDOWS.values(),(1,3)]):
                np.testing.assert_allclose(v[:,:,(t>=a+.5)&(t<=b-.5)].mean(-1),
                                           x[:,k,j][:,central],rtol=1e-10)
    save("trial_power","run pair hand band site rest_uV2 move_uV2 erd_pct shifted_rest_uV2 shifted_erd_pct site_flag",
         ([*records[i],BANDS[b],names[j],primary[i,b,j],movement[i,b,j],erd[i,b,j],
           shifted[i,b,j],alt[i,b,j],int(bad[i,j])] for i,b,j in np.ndindex(erd.shape)))
    all_trials = np.ones(len(records),bool)
    scenarios = dict(primary=all_trials,shifted=all_trials,central_screen=~reject,
                     scalp_screen=~bad.any(1),omit_R11_15=~((runs=="R11")&(pairs==15)))
    summaries, spatial, trials, channels = [], [], [], []
    for key,keep in scenarios.items():
        d = alt if key=="shifted" else erd
        rest = shifted if key=="shifted" else primary
        for hand in HANDS:
            group = (hands==hand)&keep
            same,opp = central[::2] if hand=="left" else central[::-2]
            for j,band in enumerate(BANDS):
                v = d[:,j]
                metrics = np.column_stack([rest[:,j,central].mean(1),movement[:,j,central].mean(1),
                    v[:,central],v[:,central].mean(1),v[:,same]-v[:,opp],
                    *[v[:,r].mean(1) for r in regions[1:]]])
                if key=="primary":
                    for i in np.flatnonzero(group):
                        trials.append([*records[i],band,*metrics[i],int(reject[i]),bad[i].sum()])
                means, maps = [], []
                for run in RUNS+["equal_runs"]:
                    mask = group if run=="equal_runs" else group&(runs==run)
                    a = metrics[mask]
                    if run=="equal_runs":
                        avg = np.mean(means,0)
                        if key=="primary":
                            spatial.append(np.mean(maps,0))
                    else:
                        avg = a.mean(0) if len(a) else np.full(metrics.shape[1],np.nan)
                        means.append(avg)
                        if key=="primary":
                            maps.append(v[mask].mean(0))
                            for k,ch in enumerate(names):
                                channels.append([run,hand,band,ch,rest[mask,j,k].mean(),
                                                 movement[mask,j,k].mean(),maps[-1][k]])
                    summaries.append([key,hand,band,run,len(a),sum(a[:,5]<0),sum(a[:,6]>0),
                                      np.median(a[:,5]) if len(a) else np.nan,*np.round(avg,3)])
    fields = "rest_uV2 move_uV2 C3 Cz C4 central contrast_pp posterior frontal temporal"
    save("summary","scenario hand band run n decreases predicted median_central "+fields,summaries)
    save("trial_erd","run pair hand band "+fields+" central_flag flagged_sites",trials)
    save("site_means","run hand band site rest_uV2 move_uV2 erd_pct",channels)
    plot(erd[:,:,central],hands,runs,reject,names,np.array(spatial))
    influence()


def influence():
    fig = Figure(figsize=(11,5),layout="constrained")
    axes = fig.subplots(4,2,sharex=True,sharey=True)
    for j,(run,pair) in enumerate([("R11",12),("R03",11)]):
        with np.load(ROOT/"data"/f"{CFG['subject']}{run}.npz") as z:
            data = np.concatenate([z["rest_uV"],z["movement_uV"]],2)
            for i,n in enumerate(["FP1","C3","C4","OZ"]):
                ax = axes[i,j]
                v = data[pair-1,z["channels"].tolist().index(n)]
                ax.plot(np.arange(len(v))/FS-4.2,v,lw=.6)
                ax.axvspan(-3,-1,alpha=.12)
                ax.axvspan(1,3,alpha=.13,color="orange")
                ax.set_ylabel(n)
        axes[0,j].set_title(f"{run} pair {pair}")
    fig.savefig(FIG/"13_influence.png",dpi=145)


def plot(d,hands,runs,reject,names,spatial):
    fig = Figure(figsize=(11,6),layout="constrained")
    axes = fig.subplots(2,2,sharex="col",sharey=True)
    for b,band in enumerate(BANDS):
        for j,v in enumerate([d[:,b].mean(1),d[:,b,0]-d[:,b,2]]):
            ax=axes[b,j]
            ax.axvline(0,color="#708292",lw=1)
            for h,hand in enumerate(HANDS):
                for r,run in enumerate(RUNS):
                    ids=np.flatnonzero((hands==hand)&(runs==run))
                    y=5-3*h-r
                    for i,offset in zip(ids,np.linspace(-.24,.24,len(ids))):
                        ax.scatter(v[i],y+offset,marker="x" if reject[i] else "o",
                                   color=["#007668","#b45014"][h],s=26)
            ax.set_yticks(range(5,-1,-1),[h+" "+r for h in HANDS for r in RUNS])
            ax.axhline(2.5,color="#cad2db")
            ax.grid(axis="x",alpha=.18)
            ax.set_title(band.capitalize()+"   /   "+["Central ERD (%)","C3 minus C4 (percentage points)"][j])
    fig.suptitle("S001   /   Each mark is one pair    •    Crosses indicate central screening flags")
    fig.savefig(FIG/"11_trials.png",dpi=150)
    montage=mne.channels.make_standard_montage("colin27_1005")
    lookup={n.upper():n for n in montage.ch_names}
    info=mne.create_info([lookup[n] for n in names],FS,"eeg")
    info.set_montage(montage)
    fig=Figure(figsize=(9,7),layout="constrained")
    axes=fig.subplots(2,2)
    lim=np.ceil(abs(spatial).max()/5)*5
    for i,ax in enumerate(axes.flat):
        image,_=mne.viz.plot_topomap(spatial[i],info,axes=ax,show=False,
            cmap="RdBu_r",vlim=(-lim,lim),contours=0,image_interp="linear",
            names=[n if n in ("C3","Cz","C4","Oz") else "" for n in info.ch_names])
        ax.set_title(HANDS[i//2].title()+" fist   /   "+BANDS[i%2])
    fig.colorbar(image,ax=axes,label="Mean change (%)",shrink=.8)
    fig.suptitle("S001   /   Equal run means    •    Nose up, left hemisphere on left")
    fig.savefig(FIG/"12_scalp.png",dpi=155)


if __name__=="__main__":
    main()
