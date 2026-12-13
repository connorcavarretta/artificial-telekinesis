"""Replay an EEGMMIDB recording with synchronized scalp amplitude and task cues."""

from time import perf_counter

import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Ellipse, Circle
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np

from time_series import recording_parser, load_recording, event_labels


# Schematic 10-10 rows, nose up. Extra temporal electrodes sit over the ears.
ROWS = [
    (.84, .26, "FP1 FPZ FP2"),
    (.65, .51, "AF7 AF3 AFZ AF4 AF8"),
    (.46, .72, "F7 F5 F3 F1 FZ F2 F4 F6 F8"),
    (.24, .84, "FT7 FC5 FC3 FC1 FCZ FC2 FC4 FC6 FT8"),
    (0, 1.09, "T9 T7 C5 C3 C1 CZ C2 C4 C6 T8 T10"),
    (-.24, .84, "TP7 CP5 CP3 CP1 CPZ CP2 CP4 CP6 TP8"),
    (-.46, .72, "P7 P5 P3 P1 PZ P2 P4 P6 P8"),
    (-.64, .51, "PO7 PO3 POZ PO4 PO8"),
    (-.79, .26, "O1 OZ O2"),
    (-.92, 0, "IZ"),
]
POSITIONS = {ch: (x, y) for y, width, row in ROWS
             for ch, x in zip(row.split(), np.linspace(-width, width, len(row.split())))}
RED, GREEN = "#ed4349", "#16bc78"
INK = "#111923"
GLOW = LinearSegmentedColormap.from_list("amplitude", ["#b2e7fc", "#36bdef", "#6254e8", "#ee41ad"])


def amplitude(data, fs):
    """Trailing half-second RMS after removing each window's mean."""
    count = np.minimum(np.arange(1, data.shape[1] + 1), round(fs / 2))

    def average(x):
        total = np.pad(np.cumsum(x, axis=1), ((0, 0), (1, 0)))
        end = np.arange(1, total.shape[1])
        return (total[:, end] - total[:, end - count]) / count

    rms = np.sqrt(np.maximum(0, average(data ** 2) - average(data) ** 2))
    low, high = np.percentile(rms, [10, 95], axis=1, keepdims=True)
    return np.clip((rms - low) / np.maximum(high - low, 1e-9), 0, 1)


def outline(ax, commands, fill="white", width=1.7):
    vertices, codes = [], []
    tokens = iter(commands.split())
    for command in tokens:
        code, n = {"M": (1, 1), "L": (2, 1), "Q": (3, 2), "C": (4, 3)}[command]
        for _ in range(n):
            vertices.append((float(next(tokens)), float(next(tokens))))
            codes.append(code)
    return ax.add_patch(PathPatch(Path(vertices, codes), facecolor=fill, edgecolor="black",
                                  lw=width, joinstyle="round", capstyle="round"))


def smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def hand(ax, left):
    """Palm view with mirrored open and curled finger contours."""
    ax.set_aspect("equal")
    ax.set_xlim((226, -16) if left else (-16, 226))
    ax.set_ylim(300, -8)
    ax.axis("off")
    color = RED if left else GREEN
    parts = []

    def moving(start, finish, fill=True, delay=0, width=1.7):
        patch = outline(ax, start, "white" if fill else "none", width)
        target = outline(ax, finish)
        target.remove()
        initial = patch.get_path()
        final = target.get_path()
        assert np.array_equal(initial.codes, final.codes)
        parts.append((patch, initial, final.vertices, fill, delay))

    moving("""
        M 54 279 Q 58 249 46 228 Q 21 204 21 159 L 11 91
        C 9 72 30 70 34 88 L 46 144 Q 50 149 50 139 L 42 47
        C 40 26 64 23 67 44 L 77 132 Q 81 138 81 128 L 80 24
        C 80 3 106 2 107 24 L 110 129 Q 114 135 115 126 L 123 44
        C 126 23 150 28 149 48 L 142 154 Q 142 165 150 159
        Q 175 168 170 194 Q 162 216 143 234 Q 130 246 136 279 Q 96 288 54 279
    """, """
        M 54 279 Q 58 247 44 228 Q 21 202 23 158 L 23 122
        C 23 98 59 98 59 122 L 59 145 Q 59 148 59 139 L 59 105
        C 59 81 95 81 95 105 L 95 139 Q 95 145 95 135 L 95 97
        C 95 73 131 73 131 97 L 131 136 Q 131 142 131 130 L 131 104
        C 131 80 167 80 167 104 L 167 130 Q 167 135 172 133
        Q 189 150 173 196 Q 165 217 147 231 Q 132 243 136 279 Q 96 288 54 279
    """)
    moving("M 51 164 Q 79 148 113 159 M 63 178 Q 81 178 98 193 M 73 245 Q 95 250 117 245",
           "M 51 145 Q 79 133 113 140 M 63 157 Q 81 155 98 157 M 72 245 Q 94 250 116 245",
           False, width=1.1)
    for i, (x, y) in enumerate([(23, 113), (53, 86), (89, 73), (127, 85)]):
        u = 23 + 36 * i
        v = (104, 87, 79, 86)[i]
        moving(f"M {x} {y} L {x+9} {y-1}", f"M {u+10} {v+30} L {u+25} {v+30}",
               False, width=1)
        # The curled fingertips roll down over the palm after the knuckles bend.
        moving(f"M {u} {v+22} C {u} {v+26} {u+36} {v+26} {u+36} {v+22}",
               f"M {u} {v+49} C {u} {v+77} {u+36} {v+77} {u+36} {v+49}",
               delay=.57 + .03*i)
    moving("""
        M 170 194 Q 178 179 189 158 Q 198 142 200 138 L 202 134
        C 211 114 190 106 174 128 L 150 159 Q 111 184 109 219
    """, """
        M 153 211 Q 181 197 184 154 Q 185 125 162 122 L 97 133
        C 70 140 82 171 109 169 L 140 166 Q 119 184 123 202
    """, delay=.16)
    moving("M 172 151 Q 175 154 177 155 L 179 157 Q 180 158 181 158",
           "M 92 143 Q 103 138 113 140 L 115 155 Q 99 161 93 156",
           False, delay=.16, width=1.1)
    label = ax.text(.5, -.04, "LEFT HAND" if left else "RIGHT HAND", transform=ax.transAxes,
                    ha="center", weight="bold", fontsize=11)

    def show(progress):
        tint = 1 + smooth(progress) * (np.array(to_rgb(color)) - 1)
        for patch, initial, final, fill, delay in parts:
            fraction = smooth((progress - delay) / (1 - delay))
            vertices = initial.vertices + fraction * (final - initial.vertices)
            if delay == .16:
                # Swing the thumb out around its base before folding across the palm.
                arc = 4 * fraction * (1 - fraction)
                if fill:
                    vertices[1:10] += arc * np.array([
                        [5, 0], [10, -4], [11, -10], [12, -16], [14, -24],
                        [9, -30], [-4, -25], [3, -15], [5, -5]])
                else:
                    vertices += arc * np.array([17, -19])
            patch.set_path(Path(vertices, initial.codes))
            if fill:
                patch.set_facecolor(tint)
            if delay > .5:
                patch.set_alpha(smooth(fraction * 2))
        accent = "#bc2028" if left else "#00794a"
        label.set_color(accent if progress > .5 else INK)

    return show


def scalp(ax, names):
    ax.set_aspect("equal")
    ax.set(xlim=(-1.25, 1.25), ylim=(-1.07, 1.18))
    ax.axis("off")
    for side in (-1, 1):
        ax.add_patch(Ellipse((side, 0), .39, .43, fc="white", ec="black", lw=1.7))
    outline(ax, "M -.17 .96 Q -.04 1.13 0 1.13 Q .04 1.13 .17 .96")
    ax.add_patch(Circle((0, 0), 1, fc="white", ec="black", lw=1.8))
    x, y = np.array([POSITIONS[ch] for ch in names]).T
    radii = np.linspace(1.65, .4, 11)
    clouds = [ax.scatter(x, y, linewidths=0, alpha=a, zorder=2)
              for a in np.linspace(.025, .235, len(radii))]
    for ch, cx, cy in zip(names, x, y):
        ax.text(cx, cy, ch, ha="center", va="center", fontsize=8, weight="bold", color="black")

    def update(level):
        # Match cloud diameters to the head size when the window is resized.
        scale = ax.bbox.height * 72 / ax.figure.dpi / 2.25
        for layer, factor in zip(clouds, radii):
            layer.set_sizes((scale * factor * (.075 + .19 * level)) ** 2)
            layer.set_facecolors(GLOW(level))

    return update


class Replay:
    def __init__(self, name, raw, channel=None):
        self.fs = raw.info["sfreq"]
        self.duration = raw.n_times / self.fs
        self.time = raw.times
        self.events = [(a["onset"], round(a["onset"] + a["duration"], 8), a["description"])
                       for a in raw.annotations]
        task, self.labels = event_labels(name)
        data = raw.get_data(units="uV")
        self.level = amplitude(data, self.fs)
        picks = [channel] if channel else ["C3", "C4"]
        self.traces = data[[raw.ch_names.index(ch) for ch in picks]]
        self.fig = fig = plt.figure(figsize=(13, 8), facecolor="white")
        fig.canvas.manager.set_window_title(f"EEG replay | {name}")
        fig.text(.065, .944, f"{name}   /   {task}", fontsize=16, weight="bold", color=INK)
        self.status = fig.text(.5, .944, "", fontsize=14, weight="bold", ha="center")
        self.clock = fig.text(.95, .944, "", ha="right", family="monospace", fontsize=12)
        self.ax = ax = fig.add_axes([.065, .694, .885, .207])
        ax.set(xlim=(-8, 0), ylabel="EEG (µV)")
        ax.set_xticks(range(-8, 1), [f"{i} s" for i in range(-8, 0)] + ["Now"])
        ax.grid(color="#e6ebf0")
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines["left"].set_color("#b3bec9")
        ax.tick_params(length=0, pad=6, labelsize=9)
        ax.set_ylim(*self.limits())
        self.lines = [ax.plot([], [], lw=1, color=color, label=ch)[0]
                      for ch, color in zip(picks, ("#174874", "#a0458d"))]
        ax.legend(loc="upper left", ncol=2, framealpha=.92, edgecolor="none")
        self.bands = []
        for start, end, code in self.events:
            label = self.labels.get(code)
            color = {"Left fist": RED, "Right fist": GREEN, "Both fists": "#956bd8",
                     "Both feet": "#e1ac37"}.get(label)
            if color:
                self.bands.append((start, ax.axvspan(start, end, color=color, alpha=.105, lw=0)))
        self.left = hand(fig.add_axes([.055, .155, .245, .39]), True)
        self.right = hand(fig.add_axes([.7, .155, .245, .39]), False)
        self.glow = scalp(fig.add_axes([.3, .115, .4, .503]), raw.ch_names)
        bar = fig.add_axes([.441, .087, .118, .011])
        bar.imshow(np.linspace(0, 1, 128)[None], cmap=GLOW, aspect="auto")
        bar.axis("off")
        fig.text(.43, .087, "Lower", ha="right", fontsize=9)
        fig.text(.57, .087, "Higher", fontsize=9)
        fig.text(.5, .056, "Relative EEG amplitude  ·  0.5 s", ha="center", fontsize=9)
        fig.text(.065, .035, "SPACE   Pause / play     ←  →   5 s     HOME   Restart", fontsize=9)
        fig.text(.95, .035, "Hands show recorded cues", ha="right", fontsize=9)
        self.timer = fig.canvas.new_timer(interval=33)
        self.timer.add_callback(self.tick)
        fig.canvas.mpl_connect("key_press_event", self.key)
        fig.canvas.mpl_connect("close_event", lambda _: self.timer.stop())
        self.playing = False
        self.render(0)

    def limits(self):
        lower, upper = self.traces.min(), self.traces.max()
        pad = max(1, .05 * (upper - lower))
        return lower - pad, upper + pad

    def render(self, t):
        self.position = t
        stop = min(len(self.time), int(t * self.fs) + 1)
        start = max(0, stop - round(8 * self.fs))
        for trace, line in zip(self.traces, self.lines):
            line.set_data(self.time[start:stop] - t, trace[start:stop])
        for onset, band in self.bands:
            band.set_x(onset - t)
        code = next((c for a, b, c in self.events if a <= t < b), None)
        label = self.labels.get(code, code or "No cue")
        # Integrate recent cue time so seeking and pausing preserve the exact pose.
        motion = .5
        for side, draw in (("Left fist", self.left), ("Right fist", self.right)):
            elapsed = sum(max(0., min(t, end) - max(t - motion, begin))
                          for begin, end, cue in self.events
                          if self.labels.get(cue) in (side, "Both fists"))
            draw(min(1., elapsed / motion))
        self.glow(self.level[:, stop - 1])
        self.status.set_text(f"{code}  ·  {label}" if code else label)
        self.status.set_color({"Left fist": "#bc2028", "Right fist": "#00794a"}.get(label, INK))
        state = "End" if t >= self.duration else ("Playing" if self.playing else "Paused")
        self.clock.set_text(f"{state}  {t:5.1f} / {self.duration:.1f} s")
        self.fig.canvas.draw_idle()

    def play(self):
        self.origin = perf_counter() - self.position
        self.playing = True
        self.timer.start()

    def tick(self):
        t = min(self.duration, perf_counter() - self.origin)
        if t >= self.duration:
            self.playing = False
            self.timer.stop()
        self.render(t)

    def key(self, event):
        if event.key == " ":
            if self.playing:
                self.playing = False
                self.timer.stop()
            else:
                if self.position >= self.duration:
                    self.position = 0
                self.play()
        elif event.key in ("left", "right", "home"):
            delta = 5 if event.key == "right" else -5
            self.position = 0 if event.key == "home" else np.clip(self.position + delta, 0, self.duration)
            self.origin = perf_counter() - self.position
        else:
            return
        self.render(self.position)


if __name__ == "__main__":
    parser = recording_parser(__doc__)
    args = parser.parse_args()
    channel = args.channel.strip().rstrip(".").upper() if args.channel else None
    args.channel = None  # Retain all scalp channels regardless of the trace selection.
    name, raw = load_recording(parser, args)
    if channel and channel not in raw.ch_names:
        parser.error(f"Unknown channel {channel}. Choose from {', '.join(raw.ch_names)}")
    replay = Replay(name, raw, channel)
    replay.play()
    plt.show()


