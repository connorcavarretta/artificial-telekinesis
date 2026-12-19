"""Matched participant-level views of direction, repeatability and scalp location."""
from analyze import mne, np, OUT, HANDS, BANDS, SUB, save
from summarize import read
from matplotlib.figure import Figure
from matplotlib.colors import ListedColormap

FIG=OUT/"figures"
ink="#193850"
green="#007668"
rust="#ba501e"


def people():
    rows=read("subjects")
    for mode in ["primary","short"]:
        fig=Figure(figsize=(10,8),layout="constrained")
        axes=fig.subplots(2,2)
        for j,key in enumerate(["central","side"]):
            for k,b in enumerate(BANDS):
                sel=[r for r in rows if r["mode"]==mode and r["band"]==b]
                a=np.array([[float(r[key]) for r in sel if r["hand"]==h] for h in HANDS])
                if j==0:
                    a=-a
                x,y=a
                ax=axes[j,k]
                lim=max(abs(a).max()*1.1,5)
                ax.set(xlim=(-lim,lim),ylim=(-lim,lim))
                if lim>120:
                    ticks=[v for v in [-600,-200,-80,-30,0,30,80,200,600] if abs(v)<lim]
                    ax.set_xscale("symlog",linthresh=40)
                    ax.set_yscale("symlog",linthresh=40)
                    for axis in [ax.xaxis,ax.yaxis]:
                        axis.set_ticks(ticks)
                        axis.set_ticklabels(ticks,fontsize=8)
                ax.fill_between([0,lim],0,lim,color="#d8f1ea")
                ax.axhline(0,color=ink,lw=.7)
                ax.axvline(0,color=ink,lw=.7)
                ax.scatter(x,y,c=ink,s=19,alpha=.68)
                ax.scatter(x[0],y[0],marker="*",s=200,c=rust,edgecolors="white",linewidths=.6)
                ax.set_xlabel("Left fist")
                ax.set_ylabel("Right fist")
                ax.set_title(b.capitalize()+"   /   "+["Power reduction (%)","Opposite-side advantage (pp)"][j])
                ax.text(.97,.94,f"{sum((x>0)&(y>0))} / {len(x)}",ha="right",va="top",
                        transform=ax.transAxes,color=green,weight="bold",bbox=dict(facecolor="white",edgecolor="none",alpha=.8))
        fig.savefig(FIG/(mode+".png"),dpi=145)
    fig=Figure(figsize=(11,5),layout="constrained")
    axes=fig.subplots(2,1,sharex=True)
    for j,mode in enumerate(["primary","short"]):
        a=np.full((8,len(SUB)),np.nan)
        for r in rows:
            if r["mode"]==mode:
                for k,key in enumerate(["runs_lower","runs_expected"]):
                    i=k*4+BANDS.index(r["band"])*2+HANDS.index(r["hand"])
                    a[i,SUB.index(r["subject"])]=int(r[key])
        ax=axes[j]
        im=ax.imshow(a,cmap=ListedColormap(["#b44b20","#eed1ac","#8dd0c5","#006358"]),vmin=-.5,vmax=3.5,aspect="auto",interpolation="nearest")
        ax.set_yticks(range(8),["Drop "+b+" "+h[0].upper() for b in BANDS for h in HANDS]+["Side "+b+" "+h[0].upper() for b in BANDS for h in HANDS],fontsize=8)
        ax.axhline(3.5,color="white",lw=2)
        ax.set_title(["Original reference","Short reference"][j],loc="left",fontsize=11)
    ids=[1,*range(10,110,10),109]
    axes[1].set_xticks(np.array(ids)-1,ids)
    axes[1].set_xlabel("Subject number")
    fig.colorbar(im,ax=axes,ticks=[0,1,2,3],label="Runs in predicted direction")
    fig.savefig(FIG/"repeat.png",dpi=155)


def compare():
    rows=read("comparison")
    fig=Figure(figsize=(10,4.6),layout="constrained")
    axes=fig.subplots(1,2,sharey=True)
    for ax,field,title in zip(axes,["lower_both","side_both"],["Lower central power","Predicted side for each hand"]):
        group=[r for r in rows if r["sample"]=="all"]
        for i,r in enumerate(group):
            p=100*int(r[field])/int(r["n"])
            ax.barh(7-i,p,color=green if r["band"]=="beta" else ink,height=.62)
            ax.text(p+1.2,7-i,r[field]+"/"+r["n"],va="center",fontsize=9)
        ax.set(yticks=range(7,-1,-1),yticklabels=[" / ".join([r["mode"],r["metric"],r["band"]]) for r in group],
               xlim=(0,115),xticks=[0,25,50,75,100],xlabel="Participants meeting both hand criteria (%)",title=title)
        for v in [1.5,3.5,5.5]:
            ax.axhline(v,color="#d0d9da",lw=.8)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(FIG/"comparison.png",dpi=160)


def maps():
    with np.load(OUT/"patterns.npz") as z:
        names=z["channels"].tolist()
        values=z["scalp"].mean(1)
        db=np.nanmedian(z["db"].mean(1),axis=0)
    med=np.median(values,axis=0)
    save("sites","hand band channel median_pct subjects_lower",
         ([HANDS[h],BANDS[b],names[i],med[h,b,i],sum(values[:,h,b,i]<0)] for h,b,i in np.ndindex(med.shape)))
    montage=mne.channels.make_standard_montage("colin27_1005")
    lookup={n.upper():n for n in montage.ch_names}
    info=mne.create_info([lookup[n] for n in names],160,"eeg")
    info.set_montage(montage)
    fig=Figure(figsize=(9,7),layout="constrained")
    axes=fig.subplots(2,2)
    limit=np.ceil(abs(med).max())
    for (h,b),ax in np.ndenumerate(axes):
        im,_=mne.viz.plot_topomap(med[h,b],info,axes=ax,show=False,image_interp="linear",
            names=[n if n in ("C3","C4","Cz","Oz") else "" for n in info.ch_names],
            cmap="RdBu_r",vlim=(-limit,limit),contours=0)
        ax.set_title(HANDS[h].title()+" fist   /   "+BANDS[b])
    fig.colorbar(im,ax=axes,label="Median change (%)",shrink=.78)
    fig.savefig(FIG/"scalp.png",dpi=155)
    fig=Figure(figsize=(12,6),layout="constrained")
    axes=fig.subplots(2,3,sharex=True,sharey=True)
    for (h,c),ax in np.ndenumerate(axes):
        im=ax.imshow(db[h,c],extent=(-2.55,3.55,3.5,40.5),origin="lower",aspect="auto",
                     cmap="RdBu_r",vmin=-2,vmax=2,interpolation="nearest")
        ax.axvline(0,lw=1,c=ink)
        for pos in [7.5,12.5,30.5]:
            ax.axhline(pos,c=ink,ls=":",lw=.7)
        if not h:
            ax.set_title(["C3","Cz","C4"][c])
        if not c:
            ax.set_ylabel(HANDS[h].title()+" fist   /   Hz")
        ax.set_yticks([4,8,12,20,30,40])
    fig.supxlabel("Seconds from movement cue")
    fig.colorbar(im,ax=axes,label="Median change (dB)",shrink=.85,extend="both")
    fig.savefig(FIG/"spectra.png",dpi=160)


if __name__=="__main__":
    people()
    maps()
    compare()
