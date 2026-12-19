"""Render the reviewed S001 report from EXP-002 results."""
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
with (out/"summary.csv").open() as f:
    rows = list(csv.DictReader(f))
for font,suffix in [("D",""),("B","-Bold")]:
    pdfmetrics.registerFont(TTFont(font,str(Path(get_data_path())/"fonts"/"ttf"/("DejaVuSans"+suffix+".ttf"))))
doc = canvas.Canvas(str(root/"docs/EXP-002_Motor_Execution_ERD.pdf"),pagesize=(612,792),invariant=1)
doc.setTitle("EXP-002 | Motor Execution ERD")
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
    text(430,751,section.upper(),9,"B",gray)
    doc.setStrokeColor(HexColor("#bed2d6"))
    doc.line(40,740,572,740)
    doc.line(40,42,572,42)
    text(40,25,"PRELIMINARY EEG STUDY    /    S001     •     19 DEC 2026",8,"B",gray)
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
    image=ImageReader(str(next((out/"figures").glob(name+"_*.png"))))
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


def extract(scenario="primary",pooled=True):
    return [r for r in rows if r["scenario"]==scenario and (r["run"]=="equal_runs")==pooled]


def name(r):
    return r["hand"].title()+" "+r["band"]


def nums(r,keys):
    return [f"{float(r[k]):.1f}" for k in keys.split()]


start("01   /   Summary","Motor Execution ERD")
para("Does making a fist weaken the rhythms recorded over the sensorimotor cortex? If it does, can we tell which hand moved?",14,teal)
para("We examined 45 cued fist movements in three recordings from one participant. The clearest finding was a larger mu reduction at C4 than at C3 during left-hand movement. This ordering held in every run. Right-hand movement did not reliably reverse the pattern.")
head("What the measurements support")
table([["Condition","Pairs","Central mean","Median","Power fell","Side predicted"]]+
      [[name(r),r["n"],* [v+"%" for v in nums(r,"central median_central")],r["decreases"],r["predicted"]] for r in extract()],
      [100,54,105,75,90,108])
para("Central mean gives each run equal weight. Median and counts use individual pairs. Power fell counts negative central changes. Side predicted counts pairs where the opposite hemisphere showed a lower signed change than the same side.",9,gray)
head("Movement versus rest")
para("The typical trial showed lower rhythmic power in all four comparisons. The planned arithmetic mean supported a reduction for left mu and right beta only. A few large power increases had considerable influence. Movement detection remains an open question.")
head("Left versus right")
para("For mu, 17 of 23 left trials and 13 of 22 right trials favored the predicted side. The right-hand average changed direction with baseline placement. Beta did not show the predicted mean contrast for either hand.")
para("Scope limitation. EXP-002 did not apply artifact removal. Only sensitivity analyses excluded flagged pairs. Eye, muscle and electrode activity may confound the measured power changes.",10,teal)
head("Engineering decision")
para("Do not assign left and right device commands from these two sensors on this evidence. First replicate the effect in other participants and test movement detection on unseen runs. No classifier, real-time latency or imagery performance was measured.")
para("Guide    02  Neuroscience     03-04  Acquisition and baseline     05-06  Time course     07-09  Trial and spatial results     10-11  Quality checks     12  Reproduction",9,gray)

start("02   /   Background","How to read a weaker rhythm")
head("From alpha blocking to hand movement")
para("EXP-001 compared eyes-open and eyes-closed recordings over the back of the head. Here we compare a short resting interval with the fist movement that follows it. Frequency alone cannot distinguish posterior visual alpha from central mu. Both can oscillate near ten cycles per second.")
para("Scalp EEG reflects the combined electrical effects of many neurons, especially currents associated with synaptic inputs. When their rhythmic contributions align, the measured oscillation can grow. A drop can reflect less alignment, weaker sources or shorter rhythmic bursts. EEG power does not directly count firing neurons. [2, 3]")
head("What the electrodes sample")
para("The primary motor cortex lies in front of the central sulcus and contributes to voluntary movement. The primary somatosensory cortex behind it processes touch and body position. Closing a fist engages both descending motor commands and incoming sensory feedback. Much of the hand motor pathway crosses to the opposite side of the body. [4]")
table([["Cue","Same side","Opposite side","Predicted larger reduction"],
       ["T1   Left fist","C3","C4","Right central scalp"],
       ["T2   Right fist","C4","C3","Left central scalp"]],[105,102,116,209])
para("C3 and C4 sample the left and right central scalp. Cz is on the midline. Each electrode receives signals from several sources, so the maps cannot isolate activity in a particular cortical structure.")
head("Two predictions")
para("1. Mu and beta power should fall over C3, Cz and C4 during movement. We test this separately for each hand and band.")
para("2. The drop should be larger over the hemisphere opposite the moving hand. A fixed preference for C4 would fail this test even if movement itself were easy to detect.")
para("Earlier work observed an initially contralateral response becoming bilateral during execution. We therefore examine the time course as well as the sustained response. [5]",10,gray)

start("03   /   Recordings","From continuous EEG to 45 pairs")
para("PhysioNet EEGMMIDB v1.0.0 records physical opening and closing of the indicated fist during R03, R07 and R11. We used the participant’s original recording reference and all 64 channels at 160 samples per second. [1]")
figure("01",136)
table([["Run","Rest","Left fist","Right fist","Annotated time"],
       ["R03","15","8","7","124.5 s"],["R07","15","8","7","124.5 s"],["R11","15","7","8","124.5 s"]],[90,90,105,110,137])
head("Preserving the original measurements")
para("Each 4.2 s T0 rest contains 672 samples per electrode. The following 4.1 s instruction contains 656. Each pair stays within one recording. The last 80 samples of every run were unannotated zeros. We excluded this half second and reconstructed every annotated sample exactly from the saved arrays.")
para("All samples were finite. No entire epoch was flat on any channel. The original traces remain unfiltered, without rereferencing or baseline subtraction. We detrended individual spectral windows during power estimation.")
head("Timing limitation")
para("Zero marks the instruction. We lack independent muscle onset and offset times. A visual cue, attention, preparation, movement and touch all occur within these recordings. The protocol cannot separate their contributions.")
para("All 45 pairs contribute to the main comparison. Only 42 have a following rest interval. We never join recordings to fabricate follow-up samples.",10,gray)

start("04   /   Method","Choosing a fair resting reference")
figure("07",305)
para("The upper trace shows the disturbance in R11 pair 15. The bars below show the percentage difference in resting power when the reference shifts half a second later. They do not measure movement ERD.",9,gray)
head("Equal durations on both sides of the cue")
para("The primary reference runs from -3 to -1 s and the movement interval from +1 to +3 s. Each includes 320 samples. We exclude the right endpoint. This leaves room for recovery and avoids the immediate cue transition. The alternative reference spans -2.5 to -0.5 s.")
para("Median absolute changes in the three-site resting estimate were 25.3% for mu and 16.7% for beta. The two references overlap by 75%. The shifted estimate tests sensitivity, without providing independent replication.")
head("Possible carryover")
para("After left and right movements respectively, median C3 resting beta was 203.85 and 240.64 µV². At C4 the values were 188.58 and 182.50 µV². Each group has 21 rests. These differences leave preceding movement as a possible influence. Neither interval guarantees full recovery.")

start("05   /   Spectra","Where and when power changed")
figure("09",300)
para("Read across for electrode differences and down for hand differences. Blue indicates lower power and red higher power relative to each frequency’s own resting level. Solid lines mark the cue boundaries. Dashed lines bound the two comparison intervals. The display saturates at ±4 dB.",9,gray)
head("How we estimated power")
para("We removed a linear trend from each 160-sample segment, applied a periodic Hann taper and computed a one-sided power density. Segments begin every 16 samples. The 1 Hz bins cover 4 through 40 Hz. A 0.1 s step gives a smooth timeline, but neighboring windows share 90% of their samples.")
para("For each pair and electrode, convert power to 10 log10(power) and subtract the mean resting value in dB at that frequency. Average trials within each run and then average the three runs equally. The band curves on the next page sum linear power before this log transform.")
head("What stands out")
para("Both hands show blue patches near 8-12 Hz at C4 early in the cue. Higher frequencies show a patchier pattern. Individual pixels are descriptive estimates. We did not test isolated frequencies for significance.")

start("06   /   Time course","A shared early drop at C4")
figure("10",310)
para("The shaded region spans the 4.1 s movement instruction. Each estimate represents a full second centered at the plotted time. The first center that requires subsequent rest is +3.7 s. From that point each hand contributes 21 pairs.",9,gray)
head("Why the trough is not a reaction time")
para("C4 mu reaches about -2.76 dB near +0.8 s for left and -2.93 dB near +1.0 s for right. The first value incorporates EEG from +0.3 to +1.3 s. Timing depends on the cue, actual movement, windowing and averaging. The 0.2 s difference does not establish a neural delay.")
head("What happens after the cue ends?")
para("Beta sometimes rose later in rest, but all six averages remained below their references over the first two seconds of follow-up. This does not establish a consistent immediate beta rebound. A short response could blur if movements stop at different times across trials.")
para("The time course uses a geometric reference. The planned trial measure uses an arithmetic reference. The distinction matters for this participant.",10,teal)

start("07   /   Primary results","Percentage change by run")
para("We averaged the 11 spectra fully contained in each two-second interval and summed bins 8-12 Hz for mu and 13-30 Hz for beta. All denominators were positive and finite. For each electrode and pair we computed the following signed change.")
para("ERD (%)  =  100 × (movement power / resting power - 1)",13,teal)
table([["Hand / band","Run","n","Rest","Move","C3","Cz","C4","Central","Side"]]+
      [[name(r),r["run"],r["n"],*nums(r,"rest_uV2 move_uV2 C3 Cz C4 central contrast_pp")] for r in extract(pooled=False)],
      [87,43,24,54,54,50,50,50,65,55])
para("Rest and Move are three-site mean powers in µV². C3, Cz, C4 and Central are percentages. Central averages the three electrode changes. Side is same-side change minus opposite-side change in percentage points. Positive values favor the prediction.",9,gray)
head("Equal weight for the three runs")
table([["Hand / band","Rest","Move","C3","Cz","C4","Central","Side"]]+
      [[name(r),*nums(r,"rest_uV2 move_uV2 C3 Cz C4 central contrast_pp")] for r in extract()],
      [100,63,63,57,57,57,72,63])
para("Absolute mean power fell for every hand and band. Averaging the paired ratios gives a different answer for right mu and left beta. A small resting denominator gives a large increase more leverage. The central percentage cannot be reconstructed by dividing the two group powers.",10)

start("08   /   Distributions","How repeatable was the response?")
figure("11",290)
para("Left panels show the average change over three central sites. Right panels use the same C3 minus C4 sign for both hands. Left trials should lie to the right of zero and right trials to the left. Vertical offsets within a run separate the marks.",9,gray)
head("The hand distributions overlap")
para("Mu favored the opposite side in 17 of 23 left trials and 13 of 22 right trials. For beta the counts were 10 of 23 and 11 of 22. These are descriptive signs of paired differences. They do not estimate generalization to new runs.")
para("Left mu favored C4 in each run, with a mean contrast of +16.87 percentage points. Right mu favored C3 in two runs, but R03 favored C4 by 31.21 points. This pulled the equal-run right contrast to -4.86 points.")
head("Why the earlier dB plots looked more favorable")
para("Doubling power gives +100% and halving gives -50%. These average to +25%, while +3.01 and -3.01 dB average to zero. Our dB analysis also averages individual window logs before subtraction. The percent analysis takes a ratio of arithmetic window means. Both respond differently to large increases.")

start("09   /   Scalp patterns","A wider view of the response")
figure("12",322)
para("Mean trial percentages at 64 electrodes, with linear interpolation on a standard colin27_1005 montage. All four panels share one scale. Dots mark sensor positions. Head shape and locations are approximate. Scalp voltage spreads across electrodes.",9,gray)
table([["Hand / band","Central","Posterior","Frontal","Temporal"]]+
      [[name(r),*nums(r,"central posterior frontal temporal")] for r in extract()],[121,95,107,100,109])
para("Regional changes (%) average C3/Cz/C4, O1/Oz/O2, Fp1/Fpz/Fp2 and T7/T8 respectively. These descriptive regions have different sizes and baseline powers.",9,gray)
para("Left mu fell centrally while the posterior average rose. This differs from a uniform posterior alpha drop. Frontal right mu rose strongly, and posterior beta was variable by run. Visual responses, reference effects and muscle activity remain plausible contributors. These maps do not localize cortical generators.")

start("10   /   Quality review","Which trials drive the difference?")
figure("13",240)
para("Raw EEG in µV against seconds from the cue. Blue shading marks the baseline, orange the comparison. These two right-hand trials produced the largest increases in central mu. Both passed the central screen.",9,gray)
head("R11 pair 12 and R03 pair 11")
para("In R11 pair 12, three-site mean mu rose from 163.0 to 648.8 µV². The mean of the site changes was +296.6%. In R03 pair 11, power rose from 93.6 to 263.5 µV² (+189.6%). The Fp1 excursions merit caution about eye activity. Neither trial can be labeled an artifact solely because its ratio is large.")
head("Large voltages and possible contamination")
para("R07 pairs 3 and 6 had movement ranges above 1,000 µV at Fp1, consistent with possible ocular contamination. R11 pair 15 showed a widespread resting disturbance. Its primary central mu power was 550.04 µV² versus 174.51 µV² with the shifted window. Both windows triggered flags.")
para("Annotated voltages ranged from -602 to +613 µV, well within the EDF recording range. We found no six-sample constant stretches within pairs. These checks found no clear digital clipping. They cannot exclude amplifier effects or muscle activity. No independent EMG channel verified movement.",10,gray)

start("11   /   Sensitivity","What survives screening?")
para("Within each run, electrode and interval type, we flagged peak-to-peak range or 35-55 Hz power above the median plus three scaled median absolute deviations (scale 1.4826). The primary estimate keeps all trials. Central screening removes the entire pair if any central site flags in either interval.")
table([["Analysis","Left n","Right n","L mu","R mu","L beta","R beta"]]+
      [[label,g[0]["n"],g[2]["n"],*[nums(g[i],"central")[0] for i in (0,2,1,3)]]
       for key,label in [("primary","Primary"),("shifted","Later rest"),("central_screen","Central screen"),("omit_R11_15","Omit R11 #15")]
       for g in [extract(key)]],[126,63,64,64,64,70,81])
para("Equal-run central changes (%). Later rest retains every pair. The central screen always uses the original reference. The removal of R11 pair 15 is a separate check.",9,gray)
head("Screening losses are uneven")
para("Central screening removed 8 left and 7 right pairs. R03, R07 and R11 retained 2, 6 and 7 left trials and 6, 4 and 5 right trials. Equal weighting therefore gives some small groups considerable influence.")
para("Applying the same rule across all 64 electrodes retained only five left and three right pairs. R03 lost every left trial. A balanced three-run left estimate is undefined. The strict screen has many opportunities to flag each pair and cannot establish that 37 trials were contaminated.")
head("The side comparison remains uncertain")
para("The left mu contrast was +16.9 points originally, +13.5 with later rest and +30.5 after central screening. Right mu shifted from -4.9 to +4.1 and -10.9 respectively. Neither beta contrast was positive after central screening.")
para("The central mean directions remain unchanged across the four analyses. The screened left beta mean is close to zero. There is insufficient evidence for a reliable two-command feature.",10,teal)

start("12   /   Conclusions","What this means for control")
head("Partial support for movement-related suppression")
para("We saw a time-dependent reduction in central rhythmic power. The planned mean percentage measure supports left mu and right beta suppression, with inconsistent results across runs. Median decreases across all conditions suggest a tendency worth testing. They cannot establish reliable detection on individual trials.")
head("No consistent hand reversal")
para("Left mu was the strongest candidate. The opposite right-hand pattern depended on the run and reference. No significance tests were prespecified. These are descriptive results for one participant with repeated, temporally related trials.")
head("Artifact removal is a separate research question")
para("A disturbance that raises resting power can exaggerate suppression. One that raises movement power can mask it. Screening cannot quantify either bias in retained trials. Separate experiments evaluate artifact removal.")
head("Recommended next experiment")
para("Freeze the windows and test additional participants. For each, train a movement-versus-rest detector on two runs and rotate the held-out run. Keep both halves of a pair together. Compare against a constant prediction and report false activations as well as sensitivity. Evaluate hand identity separately. Reserve motor imagery for an independent test of movement-free control.")
head("Reproduction")
para("From the repository root, run the five Python scripts listed in the EXP-002 README in order. The experiment directory contains the configuration, EDF checksums, trial tables, spectra, figures and report source. Repository base 63bc116 plus the accompanying experiment files. Python 3.12.5, MNE 1.13.2, NumPy 2.5.5, SciPy 1.18.1 and Matplotlib 3.11.2.",9.5)
head("Sources and further reading")
for title,url in [
    ("1   PhysioNet  /  EEG Motor Movement/Imagery Dataset v1.0.0","https://physionet.org/content/eegmmidb/1.0.0/"),
    ("2   American Epilepsy Society  /  The Scientific Basis of EEG","https://www.ncbi.nlm.nih.gov/books/NBK390351/"),
    ("3   Spatial-temporal structures of human alpha rhythms","https://pmc.ncbi.nlm.nih.gov/articles/PMC6872048/"),
    ("4   A Practical Review of Functional MRI Anatomy of the Language and Motor Systems","https://pmc.ncbi.nlm.nih.gov/articles/PMC6754743/"),
    ("5   Derambure et al. (1999)  /  EEG rhythms during voluntary movement","https://pubmed.ncbi.nlm.nih.gov/10093818/")]:
    text(40,y,title,9,"B",teal)
    doc.linkURL(url,(40,y-3,570,y+10),relative=0)
    y-=19
assert y>35,y
doc.save()
