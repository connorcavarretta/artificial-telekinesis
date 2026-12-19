"""Render the reviewed S001-S109 report from EXP-002 results."""
import csv
from pathlib import Path
from matplotlib import get_data_path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

root = Path(__file__).resolve().parents[1]
out = root/"results"
with (out/"cohort.csv").open() as f:
    rows = list(csv.DictReader(f))
for font,suffix in [("D",""),("B","-Bold")]:
    pdfmetrics.registerFont(TTFont(font,str(Path(get_data_path())/"fonts"/"ttf"/("DejaVuSans"+suffix+".ttf"))))
doc = canvas.Canvas(str(root/"docs/EXP-002_Cohort_109.pdf"),pagesize=(612,792),invariant=1)
doc.setTitle("EXP-002 | Motor Execution ERD across 109 participants")
doc.setAuthor("Artificial Telekinesis")
ink,teal,gray = "#142F45","#006960","#41576A"
page = 0


def text(x,y,s,size=10,font="D",color=ink):
    doc.setFillColor(HexColor(color))
    doc.setFont(font,size)
    doc.drawString(x,y,s)


def start(section,title):
    global page,y
    if page:
        assert y>35,(page,y)
        doc.showPage()
    page+=1
    doc.bookmarkPage(str(page))
    doc.addOutlineEntry(title,str(page))
    text(40,751,"ARTIFICIAL TELEKINESIS     /     EXP-002",9,"B",teal)
    text(409,751,section.upper(),9,"B",gray)
    doc.setStrokeColor(HexColor("#bed2d6"))
    doc.line(40,740,572,740)
    doc.line(40,42,572,42)
    text(40,25,"PRELIMINARY EEG STUDY    /    S001-S109     •     19 DEC 2026",8,"B",gray)
    text(542,25,f"{page:02}",9,"B",teal)
    assert pdfmetrics.stringWidth(title,"B",22)<533
    text(40,704,title,22,"B")
    y=675


def para(s,size=10.5,color=ink):
    global y
    for line in simpleSplit(s,"D",size,530):
        text(40,y,line,size,"D",color)
        y-=size*1.45
    y-=9


def head(s):
    global y
    y-=4
    text(40,y,s,13,"B",teal)
    y-=21


def figure(name,height):
    global y
    image=ImageReader(str(next((out/"figures").glob(name+".png"))))
    w,h=image.getSize()
    scale=min(532/w,height/h)
    y-=h*scale
    doc.drawImage(image,306-w*scale/2,y,w*scale,h*scale,mask="auto")
    y-=19


def table(data,widths):
    global y
    for i,row in enumerate(data):
        doc.setFillColor(HexColor(ink if not i else ("#eaf2f4" if i%2 else "#f6f9fa")))
        doc.rect(40,y-6,532,20,fill=1,stroke=0)
        x=46
        for v,w in zip(row,widths):
            font="D" if i else "B"
            assert pdfmetrics.stringWidth(v,font,9)<w-5,v
            text(x,y,v,9,font,ink if i else "#ffffff")
            x+=w
        y-=20
    y-=12

from summarize import read


def stats(mode,key):
    return [r for r in rows if r["mode"]==mode and r["metric"]==key]


def results(mode,key):
    body=[]
    for r in stats(mode,key):
        def fmt(k):
            return f"{float(r[k]):.1f}"
        body.append([r["hand"].title()+" "+r["band"],fmt("median"),fmt("low")+" to "+fmt("high"),
                     fmt("mean"),r["expected"],r["stable"]])
    table([["Condition","Median","95% interval","Mean","Expected","All 3 runs"]]+body,
          [100,70,126,66,85,85])


start("01   /   Cohort extension","Motor execution ERD across 109 people")
para("Beta power often fell when either hand moved. The hemisphere with the larger drop rarely switched reliably with the moving hand.",14,teal)
head("How often did both hands meet each prediction?")
table([["Protocol","Band","N","Power fell","Side switched","Both criteria"]]+
      [[r["mode"].title(),r["band"],r["n"],r["lower"],r["opposite"],r["both"]]
       for r in read("joint") if r["mode"] in ("primary","short")],
       [102,64,46,100,114,106])
para("Each count represents people. Power fell requires a negative central mean for each hand. Side switched requires a larger relative reduction opposite each hand. Both criteria requires all four signs in the same person.",9,gray)
head("Two protocols, one set of people")
para("All 109 participants contributed to a common short-window comparison. S088 and S092 had only 1.375 s of annotated rest, too little for the original two-second reference. The direct replication therefore uses 107 participants, including S001. These samples overlap.")
head("What proved repeatable")
para("With the original windows, 71 of 107 participants showed lower central beta for both hands. For 42, this held in every run. Only three showed the expected beta side preference for both hands in every run. The corresponding counts for mu were 26, five and two.")
head("What changed with the analysis")
para("With short windows, 41 of 109 showed lower beta for both hands. The count was also 41 when restricted to the same 107 people. Window choice materially changed the finding. A separate logarithmic summary showed more frequent decreases.")
para("Scope limitation. EXP-002 did not apply artifact removal. Only sensitivity analyses excluded flagged pairs. Eye, muscle and electrode activity may confound the apparent consistency of ERD across participants.",10,teal)
para("Next decision   Prioritize beta for a held-out movement-versus-rest test. These group comparisons do not establish individual command accuracy.",11,teal)

start("02   /   Design","A matched reference for every cue")
para("We read all 327 physical fist recordings from PhysioNet EEGMMIDB v1.0.0. T0 denotes rest, T1 a left fist and T2 a right fist in runs R03, R07 and R11. We used the recorded EEG reference and each file’s native sampling rate. [1]")
table([["Recordings","Hz","Pairs per run","Treatment"],
       ["105 standard subjects","160","15","Both protocols"],
       ["S089","160","22 / 15 / 15","Both protocols"],
       ["S100","128","12","Both protocols"],
       ["S088 and S092","128","19","Short only"]],[170,59,136,167])
para("We matched each cue to its immediately preceding rest. Durations vary. Annotated end times and subsequent onsets differed by up to 75 ms. We anchored samples to the actual cue onset, rounded to the nearest sample. Comparison windows stayed within the paired intervals.")
head("4,927 pairs with no duplicated trials within a protocol")
table([["Protocol","Left","Right","Rest (seconds)","Movement (seconds)"],
       ["Primary","2,413","2,400","-3.0 to -1.0","+1.0 to +3.0"],
       ["Short","2,471","2,456","-1.3 to -0.1","+1.4 to +2.6"]],[94,65,65,135,173])
para("The short protocol centers the task interval at the same time and reduces both windows to 1.2 s. The later baseline sits closer to the next cue. Duration and placement change together, so their separate effects cannot be inferred.")
head("What the EEG can tell us")
para("Mu overlaps visual alpha in frequency. A decrease over central electrodes can reflect less coordinated rhythmic currents or weaker rhythmic sources. Movement engages motor commands and sensory feedback. Both hemispheres can participate. Attention to the cue, reference effects and muscle activity may contribute. [2, 3]")
para("We record an instruction time. No independent muscle measurement establishes when each participant actually moved.",10,gray)

start("03   /   Endpoints","From a trial to a cohort estimate")
head("1   Estimate linear power")
para("Remove a linear trend from each one-second segment, apply a periodic Hann taper and compute a one-sided power spectrum. Advance by 100 ms, rounding each offset to the native sample grid. Average 11 segments for each primary window or three for each short window. Sum 1 Hz bins 8-12 for mu and 13-30 for beta. Power is in µV².")
head("2   Calculate the signed change for every electrode")
para("Change (%)  =  100 × (movement power / rest power - 1)",12,teal)
para("A reduction from 100 to 70 µV² is -30%. The central effect averages these changes across C3, Cz and C4. We retain the sign used in S001. Only the top scatterplots invert it so the predicted effect lies in the upper right.")
head("3   Ask whether the stronger response changes sides")
table([["Hand","Opposite","Same","Side advantage in percentage points"],
       ["Left","C4","C3","C3 change minus C4 change"],
       ["Right","C3","C4","C4 change minus C3 change"]],[75,87,68,302])
para("A positive advantage means the opposite-side change is lower. This can happen even when both channels increase. We count central suppression and the predicted ordering separately. Cz contributes only to the central effect.")
head("4   Keep people as the independent units")
para("Average trials within each hand and run, then average all three runs equally. Report the median across participants, the arithmetic mean for comparison and the number with the predicted sign. The all-runs count requires that sign in each run separately.")
para("Intervals are 2.5th and 97.5th percentiles from 10,000 bootstrap resamples of participants for each median. They describe sampling variation, without adjustment for multiple comparisons. Window overlap and repeated trials do not add independent subjects.",10,gray)

start("04   /   Direct replication","Beta fell more often than mu")
results("primary","central")
para("Central power change (%) for 107 people. Expected counts negative three-run means. All 3 runs requires a decrease in every run for that hand. Intervals refer to the median.",9,gray)
head("Power reduction depended on the band")
para("Left beta fell in 87 of 107 people (81%). Right beta fell in 77 (72%). The median changes were approximately -13% and -11%. Both median intervals lie below zero. Across both hands, 71 participants showed a decrease, including 42 with a decrease in all six hand-by-run comparisons.")
para("For mu, fewer than half showed a negative participant mean for either hand separately. The middle half of right mu changes ranged from -6.6% to +24.5%. Large increases made the arithmetic means higher than the medians.")
head("How unusual was S001?")
table([["Condition","S001 central","Cohort median","S001 side","Cohort side median"],
       ["Left mu","-9.4%","+0.9%","+16.9 pp","-4.5 pp"],
       ["Right mu","+11.9%","+4.5%","-4.9 pp","+0.4 pp"],
       ["Left beta","+2.5%","-13.0%","-14.4 pp","+0.3 pp"],
       ["Right beta","-3.8%","-10.8%","-9.1 pp","+2.0 pp"]],[95,96,116,82,143])
para("Only two of the other 106 participants matched S001’s four central signs. Its left mu side advantage exceeded 97 of the other 106 estimates. Fifteen people, including S001, showed the expected left mu side preference in all three runs.")
para("These are descriptive comparisons with the original case. S001 is included in every cohort estimate on this page.",9,gray)

start("05   /   Laterality","Did the stronger reduction switch sides?")
figure("primary",364)
para("Each dot is one participant. The orange star marks S001. Both axes point toward the prediction in the green quadrant. Upper panels show reduction, the negative of signed ERD. Lower panels show opposite-side advantage in percentage points. Wide-range axes compress beyond ±40 using a symmetric log scale.",9,gray)
results("primary","side")
para("Side advantage in percentage points. Expected counts positive values. For right beta the median advantage was only 2.0 points. The direction held in every run for 25 people, and for both hands in every run for only three.",10)

start("06   /   All participants","The shared short-window analysis")
figure("short",345)
para("Same conventions as page 5, now with all 109 participants and independently scaled axes. Short windows yield fewer spectral averages. Extreme percentage increases can result from small resting denominators.",9,gray)
results("short","central")
para("Percentage changes. S088 and S092 both showed positive central changes in both bands for both hands. Restricting this short analysis to the original 107 still gives only 11 mu and 41 beta decreases across both hands. The protocol change explains the count difference here.",10)

start("07   /   Repeatability","Which patterns survived all three runs?")
figure("repeat",260)
para("Each column follows one person, ordered S001 to S109. Dark green means all three run means favored the prediction. Orange means none. White columns in the upper panel mark S088 and S092. Drop tests central suppression. Side tests the expected hemispheric ordering.",9,gray)
head("Requiring a response for both hands")
table([["Protocol","Band","People","Drop","Drop all runs","Side","Side all runs"]]+
      [[r["mode"],r["band"],r["n"],r["lower"],r["lower_all_runs"],r["opposite"],r["opposite_all_runs"]]
       for r in read("joint") if r["mode"] in ("primary","short","screen")],
      [85,54,64,57,103,59,110])
para("The primary beta side ordering was correct for both hands in 32 people. Another 23 favored C4 for both, 32 favored C3 for both and 20 showed the reverse of the predicted switch. A fixed side bias can look promising when only one hand is examined.")
para("Repeated direction is a stricter description than an average effect. With only three runs it is still an uncertain measure of future performance.",10,gray)

start("08   /   Rhythms","How the group response unfolded")
figure("spectra",275)
para("Original-protocol participants. Blue is lower and red higher power relative to resting dB at the same frequency. The black line is cue onset. Dotted lines bound the mu and beta bins. The color scale clips at ±2 dB.",9,gray)
head("A shared response at both lateral sensors")
para("Power drops around 8-12 Hz and across much of beta after the cue for both hands. The reduction spans C3 and C4 and is also visible at Cz. This is compatible with bilateral engagement during repeated execution. It does not establish that each person has the same pattern.")
head("Why a blue mu band can coexist with positive mean ratios")
para("Each pixel averages log power changes across trials and runs, then takes the participant median. The primary estimate forms percentage ratios of arithmetic band powers. They weight upward excursions differently and combine frequencies in a different order.")
para("The map uses one-second windows centered from -2.5 through +3.5 s. A point at zero includes half a second after the cue. A sharp low-frequency rise near the instruction may include visual or movement-related transients. No pixel identifies precise movement onset.",10,gray)

start("09   /   Spatial context","Where the beta decrease was largest")
figure("scalp",320)
para("Top view, nose upward. Color shows the median of subject mean percentage changes at each electrode among 107 participants. The same scale applies to every map. Locations use a 64-channel template with linear interpolation.",9,gray)
sites={(r["hand"],r["band"],r["channel"]):float(r["median_pct"]) for r in read("sites")}
channels=["C3","CZ","C4","OZ","FPZ","T7","T8"]
table([["Condition",*channels]]+[[h.title()+" "+b,*[f"{sites[h,b,c]:.1f}" for c in channels]]
      for b in ["mu","beta"] for h in ["left","right"]],[105,61,61,61,61,61,61,61])
para("Central beta medians were more negative than those at Oz or the temporal sites. Mu showed larger positive changes at frontopolar and posterior sites. Scalp signals share sources. A central topography supports a sensorimotor contribution without identifying its cortical origin.")
para("Medians are taken separately at each electrode. Subtracting the displayed C3 and C4 medians will generally differ from taking the median of individual differences.",9,gray)

start("10   /   Robustness","How much depends on the statistic?")
figure("comparison",245)
para("Bars count participants meeting the criterion for both hands. Primary uses 107 people. Short uses all 109. The dB sensitivity calculation converts each trial’s integrated movement/rest power ratio to 10 log10(ratio) before averaging. It differs from the frequency-resolved maps.",9,gray)
head("The size of a rare increase matters")
para("Doubling and halving power give +100% and -50%. Their average is +25%. The same changes give approximately +3 and -3 dB, which average to zero. A very small resting power can dominate a mean of percentages. Neither method should be selected solely for a favorable result.")
para("Using log ratios, 98 of 107 participants showed lower beta for both hands under the original timing and 86 of 109 under short timing. Mu also changed markedly with the statistic. Those counts represent a different endpoint from the original percentage result.")
head("Direction was less reliable across methods")
para("The count with the predicted beta side reversal ranged from 27 of 107 to 36 of 109 across these four analyses. A sign comparison alone provides no estimate of command accuracy. Small side differences can alternate around zero from run to run.")

start("11   /   Quality checks","Screening and baseline sensitivity")
para("We flagged a pair if either the resting or movement interval exceeded the within-run electrode median plus three scaled median absolute deviations in voltage range or 35-55 Hz power. Scaling used 1.4826. Zero spread also triggered review. The primary analysis retains all eligible trials.")
head("How many people met each condition for both hands?")
table([["Analysis","Band","N","Drop","Side","Both","Side all runs"]]+
      [[r["mode"],r["band"],r["n"],r["lower"],r["opposite"],r["both"],r["opposite_all_runs"]]
       for r in read("joint") if r["mode"]!="short"],[98,70,50,58,58,76,122])
para("Shifted uses -2.5 to -0.5 s rest with unchanged task timing. Screen excludes pairs flagged at C3, Cz or C4. Strict excludes a pair for any of 64 electrodes. Every included person needs at least one retained trial per hand in each run for these joint counts.",9,gray)
head("Central screening kept all 107 people")
para("The central check flagged 587 of 2,413 left pairs and 631 of 2,400 right pairs. After screening, the median beta changes were -15.6% left and -13.6% right. The number showing a two-hand beta decrease rose from 71 to 78. The side-switch count fell from 32 to 28.")
para("The strict screen flagged 3,848 of 4,813 pairs and left only 29 complete participants. Multiple electrodes give many chances to trigger a flag. This selected subset cannot stand in for the cohort.")
para("Dropping the only 128 Hz participant in the primary group, S100, left 70 of 106 with a beta decrease for both hands and 31 of 106 with the predicted beta reversal. Neither sampling rate nor central screening resolved the directional inconsistency.",10,gray)

start("12   /   Conclusions","Implications for embedded control")
head("Prioritize movement detection")
para("The strongest population pattern was a beta decrease across central electrodes. The effect is compatible with sensorimotor engagement during repeated fist movement, although its size and prevalence depend on the estimator and window. Mu was particularly sensitive to large ratios. S001’s consistent left mu advantage was uncommon.")
head("Keep hand identity as a separate test")
para("A bilateral fall in power can help identify a movement period without indicating which hand moved. The original C3/C4 hypothesis rarely held across all three runs for both hands. The evidence does not justify directly assigning physical commands from the sign of that difference.")
head("Artifact removal is outside this experiment")
para("Contamination during rest or movement can exaggerate or mask suppression and alter C3/C4 differences. The gap between percentage and log estimates cannot establish how much bias artifacts introduced. Separate experiments evaluate artifact removal.")
head("Recommended evaluation")
para("Freeze the reference, band and feature definition before evaluating a decoder. Rotate a complete held-out run within each person, keep adjacent windows together and fit calibration on training data only. Report per-person balanced accuracy, false activations during rest and decision latency. Test a new participant separately from a calibrated user.")
para("Use independent recordings for confirmation because this cohort informed feature choice. Evaluate imagined movement separately. This study lacks verified movement timing, independent muscle signals and evidence of movement-free control.")
head("Reproduction and sources")
para("The cohort README lists the scripts and outputs. The original S001 tables were reproduced to published rounding. SHA-256 checks covered all 39 pre-existing experiment files. The appendix gives participant values for both protocols. Code base 63bc116 plus the accompanying cohort scripts.",9.5)
for label,url in [
    ("1    PhysioNet   /   EEG Motor Movement/Imagery Dataset v1.0.0","https://physionet.org/content/eegmmidb/1.0.0/"),
    ("2    American Epilepsy Society   /   The Scientific Basis of EEG","https://www.ncbi.nlm.nih.gov/books/NBK390351/"),
    ("3    Derambure et al.   /   Rhythms during voluntary movement (1999)","https://pubmed.ncbi.nlm.nih.gov/10093818/")]:
    text(40,y,label,9,"B",teal)
    doc.linkURL(url,(40,y-3,570,y+10),relative=0)
    y-=19

lookup={(r["subject"],r["mode"],r["band"],r["hand"]):r for r in read("subjects")}
for first in range(1,110,22):
    last=min(first+21,109)
    start("Appendix   /   Individuals",f"Participants S{first:03} to S{last:03}")
    para("Each entry is the person’s central percentage change averaged equally over three runs. Negative values indicate lower power during movement. A dash indicates insufficient rest for the original window.",10)
    text(101,y-4,"Original timing",12,"B",teal)
    text(337,y-4,"Short timing",12,"B",teal)
    y-=25
    grid=[["ID","L mu","R mu","L beta","R beta","L mu","R mu","L beta","R beta"]]
    for i in range(first,last+1):
        sid=f"S{i:03}"
        row=[sid]
        for mode in ["primary","short"]:
            for b in ["mu","beta"]:
                for h in ["left","right"]:
                    r=lookup.get((sid,mode,b,h))
                    row.append(f"{float(r['central']):.1f}" if r else "-")
        grid.append(row)
    table(grid,[55]+[59]*8)
    para("L and R identify the cued hand. The first four estimates use the original two-second windows. The final four use 1.2 s windows. See subjects.csv for electrode values, side advantages and run consistency.",9,gray)
assert y>35,y
doc.save()



