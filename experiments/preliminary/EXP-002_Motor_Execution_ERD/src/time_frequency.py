"""Cue-aligned spectral power, in dB relative to mean resting dB."""
import csv

import numpy as np
from matplotlib.figure import Figure
from scipy.signal import spectrogram

from baseline import CFG, FS, OUT, ROOT, SITES, WINDOWS

HANDS = {"T1": "Left fist", "T2": "Right fist"}
BANDS = ["mu", "beta"]
COLORS = ["#00766e", "#995527", "#5147ab"]
RUNS = sorted(CFG["counts"])


def spectra():
    blocks, labels, runs, pairs = [], [], [], []
    for run in RUNS:
        with np.load(ROOT/"data"/f"{CFG['subject']}{run}.npz") as z:
            picks = [z["channels"].tolist().index(c.upper()) for c in SITES]
            rest, move = (z[k][:, picks] for k in ("rest_uV", "movement_uV"))
            np.testing.assert_equal(z["sampling_hz"], FS)
            np.testing.assert_equal(z["movement_stop"][:-1], z["rest_start"][1:])
            # Only append genuine T0 samples from the same run. Trim the
            # padded final pair before using any window that overlaps padding.
            tail = np.zeros_like(rest)
            tail[:-1] = rest[1:]
            f, t, p = spectrogram(np.concatenate((rest, move, tail), axis=-1),
                                  fs=FS, window="hann", nperseg=FS, noverlap=FS-FS//10,
                                  detrend="linear", scaling="density", mode="psd")
            t = np.round(t-rest.shape[-1]/FS, 3)
            keep = (f >= 4) & (f <= 40)
            p = p[:, :, keep]
            p[-1, :, :, t > 3.6] = np.nan
            blocks.append(p)
            labels.extend(z["movement_labels"])
            runs.extend([run]*len(rest))
            pairs.extend(range(1, len(rest)+1))
    return (np.concatenate(blocks), f[keep], t, np.array(labels),
            np.array(runs), np.array(pairs))


def inside(t, interval):
    a, b = interval
    return (t >= a+.5) & (t <= b-.5)


def verify(p, f, t, runs, pairs):
    lookup = {(r, i): k for k, (r, i) in enumerate(zip(runs, pairs))}
    with (OUT/"baseline.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(runs)*len(SITES)*len(WINDOWS)
    for row in rows:
        k = lookup[row["run"], int(row["pair"])]
        for band in BANDS:
            value = band_power(p[k, SITES.index(row["channel"])], f, band)
            mask = inside(t, WINDOWS[row["window"]])
            np.testing.assert_allclose(value[mask].mean(), float(row[band+"_uV2"]),
                                       atol=6e-6, rtol=0)


def band_power(p, f, band):
    lo, hi = CFG["bins_hz_inclusive"][band]
    return p[..., (f >= lo) & (f <= hi), :].sum(axis=-2)


def relative(x, t, base):
    db = 10*np.log10(x)
    return db-db[..., inside(t, base)].mean(axis=-1, keepdims=True)


def average(x, mask, t, runs):
    # Show all pairs until the end of the last complete movement window.
    out = np.empty(x.shape[1:])
    for section, valid in [(t <= 3.6, mask), (t > 3.6, mask & np.isfinite(x[:,0,0,-1]))]:
        out[..., section] = np.mean([x[valid & (runs == r)][..., section].mean(axis=0)
                                    for r in RUNS], axis=0)
    return out


def timing(ax):
    for pos in (0, 4.1):
        ax.axvline(pos, color="#263340", lw=1.25)
    for a,b in (WINDOWS["primary"], (1,3)):
        for pos in (a,b):
            ax.axvline(pos, color="#364956", lw=.75, ls="--")
    ax.set(xticks=[-3,-1,0,1,3,4.1,6,7.5], xlim=(-3.75,7.85))


def figures(maps, curves, t, labels, runs):
    folder = OUT/"figures"
    fig = Figure(figsize=(14, 7.5), layout="constrained")
    axes = fig.subplots(2,3,sharex=True,sharey=True)
    lines = Figure(figsize=(12, 7), layout="constrained")
    panels = lines.subplots(2,2,sharex=True,sharey=True)
    for i,(label,hand) in enumerate(HANDS.items()):
        mask = labels == label
        m = average(maps, mask, t, runs)
        b = average(curves, mask, t, runs)
        for j,site in enumerate(SITES):
            ax = axes[i,j]
            im = ax.imshow(m[j], origin="lower", aspect="auto", interpolation="nearest",
                           extent=[t[0]-.05,t[-1]+.05,3.5,40.5], cmap="RdBu_r", vmin=-4,vmax=4)
            for y in (7.5,12.5,30.5):
                ax.axhline(y,lw=.6,ls=":",color="#303743")
            timing(ax)
            ax.set_yticks([4,8,12,20,30,40])
            role = ["opposite","midline","same side"][2-j if i==0 else j]
            ax.set_title(f"{site}   /   {role}")
            if j == 0:
                ax.set_ylabel(f"{hand}   •   {mask.sum()} pairs\nFrequency (Hz)")
        for j,band in enumerate(BANDS):
            ax = panels[j,i]
            ax.axhline(0,color="#73818a",lw=.8)
            ax.axvspan(0,4.1,color="#edf1f4")
            timing(ax)
            for k,site in enumerate(SITES):
                ax.plot(t,b[k,j],color=COLORS[k],lw=1.9,label=site,
                        ls="--" if k==1 else "-")
            ax.set_title(f"{hand}   /   {band.capitalize()}")
            if i==0:
                ax.set_ylabel("Change (dB)")
    fig.colorbar(im, ax=axes, label="Change from resting level (dB)", shrink=.85, extend="both")
    fig.suptitle("S001   /   Frequency by time     •     Blue = lower power     /     Red = higher power", weight="bold",fontsize=16)
    panels[0,0].legend(ncol=3,fontsize=9,loc="lower left")
    lines.suptitle("S001   /   Band power relative to rest     •     Shading marks the movement cue",weight="bold",fontsize=15)
    for chart,name in [(fig,"09_time_frequency"),(lines,"10_band_courses")]:
        chart.supxlabel("Seconds from cue   |   Rest reference −3 to −1   •   Movement comparison +1 to +3   •   Next rest begins +4.1", fontsize=11)
        chart.savefig(folder/(name+".png"),dpi=140)


def main():
    p,f,t,labels,runs,pairs = spectra()
    verify(p,f,t,runs,pairs)
    assert np.all(np.isfinite(p[...,t<=3.6])) and np.nanmin(p)>0
    maps = relative(p,t,WINDOWS["primary"])
    bands = np.stack([band_power(p,f,b) for b in BANDS],axis=2)
    curves = relative(bands,t,WINDOWS["primary"])
    figures(maps, curves, t, labels, runs)
    np.savez_compressed(OUT/"spectra.npz", psd_uV2_per_Hz=p, frequency_hz=f,
                        time_s=t, labels=labels, runs=runs, pairs=pairs, channels=SITES)
    with (OUT/"time_frequency.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["reference","period","hand","run","n","band",*SITES])
        for key,base in [*WINDOWS.items(), ("omit_R11_15",WINDOWS["primary"])]:
            db = relative(bands,t,base)
            for period,interval in [("movement",(1,3)),("recovery",(4.1,6.1))]:
                values = db[...,inside(t,interval)].mean(axis=-1)
                for label,hand in HANDS.items():
                    mask = (labels==label) & np.isfinite(values[:,0,0])
                    if key=="omit_R11_15":
                        mask &= ~((runs=="R11") & (pairs==15))
                    by_run = [values[mask & (runs==r)].mean(0) for r in RUNS]
                    for run,v in zip(RUNS+["equal_runs"],by_run+[np.mean(by_run,axis=0)]):
                        n = mask.sum() if run=="equal_runs" else (mask & (runs==run)).sum()
                        for j,band in enumerate(BANDS):
                            w.writerow([key,period,hand,run,n,band,*v[:,j].round(3)])


if __name__ == "__main__":
    main()
