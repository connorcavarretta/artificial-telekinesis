"""Render the reviewed EXP-001 report from the experiment results."""
import csv
import json
from importlib.metadata import version
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

INK, TEAL, GRAY = "#102C40", "#006D68", "#415C6C"


def build_report(folder):
    def read(name):
        with (folder / (name + ".csv")).open() as f:
            return list(csv.DictReader(f))

    info = json.loads((folder / "inspection.json").read_text())
    power = [r for r in read("alpha_power") if r["variant"] == "filtered"]
    ranks = read("electrode_power")
    pairs = read("temporal_overlap")
    mean = power[-1]
    # Prose is specific to these recordings and the reviewed analysis.
    if (info["config"]["subject"] != "S001" or ranks[0]["channel"] != "PO8"
            or round(float(mean["blocking_pct"]), 2) != 92.76
            or len(read("alpha_power_windows")) != 892):
        raise ValueError("Results changed. Review EXP-001 interpretation before publishing.")

    path = folder.parent / "docs/EXP-001_Alpha_Blocking.pdf"
    pdf = Canvas(str(path), pagesize=(612, 792), invariant=True)
    pdf.setTitle("EXP-001 | Alpha blocking in S001")
    pdf.setAuthor("Artificial Telekinesis")
    pdf.setSubject("Occipital EEG during eyes-open and eyes-closed baselines")

    def text(y, s, size=11, color=INK, x=44, font="Helvetica"):
        pdf.setFillColor(HexColor(color))
        pdf.setFont(font, size)
        pdf.drawString(x, 792-y, s)

    def para(y, s, size=11):
        for line in simpleSplit(s, "Helvetica", size, 524):
            text(y, line, size)
            y += size + 5
        return y

    def heading(y, s):
        text(y, s, 14, TEAL, font="Helvetica-Bold")

    def page(n, section, title):
        if n > 1:
            pdf.showPage()
        pdf.bookmarkPage(str(n))
        pdf.addOutlineEntry(section, str(n))
        text(40, "ARTIFICIAL TELEKINESIS    /    EXP-001", 9, TEAL, font="Helvetica-Bold")
        text(40, section.upper(), 9, GRAY, 424)
        pdf.setStrokeColor(HexColor("#A8C8CB"))
        for y in (53, 744):
            pdf.line(44, 792-y, 568, 792-y)
        text(91, title, 25, INK, font="Helvetica-Bold")
        text(763, "PRELIMINARY EXPERIMENTS     /     S001     /     EEGMMIDB 1.0.0", 8, GRAY)
        text(763, f"{n:02}    /    06", 9, TEAL, 528)

    def figure(y, name, height):
        pdf.drawImage(str(folder / f"figures/{name}.png"), 40, 792-y-height,
                      532, height, preserveAspectRatio=True, mask="auto")

    def table(y, rows, widths):
        for i, row in enumerate(rows):
            pdf.setFillColor(HexColor(INK if not i else "#EBF4F4" if i % 2 else "#F7FAFA"))
            pdf.rect(44, 792-y-22, 524, 22, fill=1, stroke=0)
            x = 52
            for value, width in zip(row, widths):
                text(y+15, value, 10, "#FFFFFF" if not i else INK, x,
                     "Helvetica-Bold" if not i else "Helvetica")
                x += width
            y += 22

    page(1, "Primary finding", "Alpha blocking in S001")
    para(124, "Mean occipital alpha power was 13.80 times higher in the eyes-closed baseline. All three prespecified electrodes showed the predicted direction of change.", 14)
    figure(180, "10_alpha_power", 240)
    table(438, [["Electrode", "Open (µV²)", "Closed (µV²)", "Difference (µV²)", "Blocking"]] +
          [[r["channel"], *[f"{float(r[k]):,.2f}" for k in
            ("open_uV2", "closed_uV2", "delta_uV2")], f"{float(r['blocking_pct']):.2f}%"]
           for r in power], [95, 96, 108, 137, 88])
    heading(581, "The hypothesis is supported for these two recordings")
    para(605, "We predicted higher 8–13 Hz power with eyes closed, averaged over O1, Oz and O2. The open run had 92.76% less alpha power than the closed run. Alpha accounted for 15.68% of 1–40 Hz power with eyes open and 66.80% with eyes closed.")
    para(678, "The runs were recorded separately. Their difference describes one participant and cannot establish the time course of eye opening or performance on new recordings.")

    page(2, "Recording quality", "From raw traces to usable baselines")
    para(121, "Posterior alpha rhythms often weaken during visual engagement. To examine this effect, we compared PhysioNet EEG Motor Movement/Imagery Dataset runs S001R01 (eyes open) and S001R02 (eyes closed). Run IDs distinguish the conditions. Both annotations read T0.")
    figure(180, "02_five_seconds", 263)
    text(459, "Raw O1, Oz and O2 traces from the middle five seconds of each run, on equal voltage scales.", 10, GRAY)
    heading(496, "What we kept")
    para(519, "Both EDF files matched their SHA-256 manifest. Each contained 64 channels at 160 Hz. We retained 9,632 samples per channel (60.2 s), excluding the final 128 all-zero samples outside T0. All values were finite and no channel was flat over a full run.")
    heading(587, "How we handled possible artifacts")
    para(611, "Frontal swings at 24–26 s and 37–39 s in R01 may reflect eye movements. A posterior burst near 25 s overlaps one of these events. We kept both intervals in the primary comparison and omitted overlapping windows only in the sensitivity analysis.")
    para(677, "We filtered each continuous run forward and backward with a 1–40 Hz Butterworth filter (order parameter 4, second-order sections, 3 s odd extension). We retained the original reference, whose acquisition configuration remains unverified.")

    page(3, "Spectral analysis", "A 10 Hz peak drives the difference")
    figure(109, "08_psd_filtered", 280)
    para(411, "At 10 Hz, mean power spectral density (PSD) reached 2,588.91 µV²/Hz with eyes closed and 34.73 µV²/Hz with eyes open. The 74.55-fold contrast describes one frequency. Integrating the entire 8–13 Hz band gives the smaller 13.80-fold contrast.")
    heading(481, "How we calculated the primary result")
    para(504, "Welch estimation averaged 29 mean-centered, Hann-weighted 4 s windows per run with 50% overlap. The final 0.2 s did not complete a window. We integrated the linear, one-sided PSD by trapezoids over 21 points spaced 0.25 Hz apart, then averaged the three electrode powers.")
    para(567, "For open power O and closed power C, blocking equals 100 × (C − O) / C. Using O as the denominator instead gives a 1,280.43% increase. Relative alpha divides band power by 1–40 Hz power within each condition.")
    table(627, [["Analysis", "Open (µV²)", "Closed (µV²)", "Ratio", "Blocking"]] +
          [[r["variant"].capitalize(), f"{float(r['open_uV2']):,.2f}", f"{float(r['closed_uV2']):,.2f}",
            f"{float(r['closed_over_open']):.2f}×", f"{float(r['blocking_pct']):.2f}%"]
           for r in read("alpha_power") if r["channel"] == "Mean"], [114, 116, 120, 78, 96])
    text(733, "Screening retained 24 open and 29 closed windows. These checks reuse the same two recordings.", 9, GRAY)

    page(4, "Temporal stability", "Window timing changes the result")
    figure(105, "11_alpha_time", 320)
    table(438, [["Duration", "Windows per run", "Absolute power", "Relative power"]] +
          [[f"{s} s", str(n), *[f"{float(r['closed_gt_open_pct']):.2f}%" for r in pairs
            if r["variant"] == "filtered" and r["seconds"] == s]]
           for s, n in zip(("0.5", "1", "2", "4"), (239, 119, 59, 29))], [102, 145, 142, 135])
    para(568, "Percentages count cross-run pairs in which the closed window exceeded the open window. Overlap makes these comparisons dependent. They cannot estimate classifier accuracy. Half-second windows have coarse 2 Hz spacing, which limits band-edge precision.", 10.5)
    heading(633, "A one-second shift exposed an overlap")
    para(656, "On the original 4 s grid every closed value exceeded every open value. Shifting the grid by 1 s centered the 23–27 s window on the flagged burst. Open power reached 1,619.57 µV², above the closed minimum of 1,198.49 µV². Relative power still separated the runs, with an open maximum of 36.95% and a closed minimum of 44.82%.")

    page(5, "Spatial distribution", "The largest changes were posterior")
    figure(106, "13_absolute", 231)
    figure(345, "14_change", 231)
    para(597, "All 64 electrodes showed higher closed power. PO8 ranked first for absolute increase (3,747.13 µV²) and blocking (95.35%). O1, O2 and Oz ranked second, third and sixth by blocking. The primary comparison retains the original electrode selection.")
    para(666, "The top maps share a scale. The lower maps use different units. Black dots mark template sensor positions. Linear interpolation between sensors and extrapolation toward the outline estimate the display surface. These maps cannot locate cortical sources.", 10.5)

    page(6, "Interpretation", "What the recordings establish")
    heading(127, "The effect is large and consistent across processing choices")
    para(151, "The raw and filtered baselines both show 92.76% blocking. Omitting five potentially contaminated windows yields 93.61%. Screening can also discard genuine rhythms, so the full filtered baselines remain the primary evidence.")
    heading(224, "What remains uncertain")
    para(248, "One participant completed one run per condition in a fixed order. Run order and changes in alertness could contribute. Nearby sensors share electrical fields. Neither the electrodes nor the overlapping windows provide independent replications. We report descriptive effects without a population significance test.")
    heading(337, "Next experiment")
    para(361, "Repeat the prespecified comparison across additional participants. Evaluate PO8 separately on held-out recordings. Compare one- and two-second windows with four-second estimates using several start offsets. Test causal filtering and latency before drawing real-time conclusions.")
    heading(439, "Evidence for the six ticket criteria")
    table(455, [["Criterion", "Evidence in the experiment folder"],
                ["Time-domain plots", "results/figures/01–06   ·   page 2"],
                ["PSD comparisons", "results/psd.csv and figures 07–09   ·   page 3"],
                ["Integrated alpha power", "results/alpha_power.csv   ·   pages 1 and 3"],
                ["Spatial distribution", "results/electrode_power.csv and figures 13–15   ·   page 5"],
                ["Hypothesis evaluation", "Primary comparison and limitations   ·   pages 1 and 6"],
                ["Methods and findings", "README.md, docs/ and this report"]], [192, 332])
    heading(636, "Reproduce from the repository root")
    text(657, "python experiments/preliminary/EXP-001_Alpha_Blocking/src/run_experiment.py", 10, INK, 44, "Courier")
    text(680, "Use the root requirements.txt, config/experiment.json and the two local EDF files in eegdata/S001/.", 10)
    text(698, "Analysis base 3b3d98f plus local Phases 7–8. File hashes are in results/inspection.json.", 10)
    text(718, "Python " + info["python"] + "   /   " + "   /   ".join(
        f"{pkg} {version(pkg)}" for pkg in ("mne", "numpy", "scipy", "matplotlib", "reportlab")), 9, GRAY)
    pdf.save()
    print(path)


if __name__ == "__main__":
    build_report(Path(__file__).resolve().parents[1] / "results")
