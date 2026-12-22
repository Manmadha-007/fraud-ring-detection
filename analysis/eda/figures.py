"""Static figures for the project report. Read only saved aggregate statistics."""

import json
import os

from common import OUT, ROOT

os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "eda-mpl"))
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, PercentFormatter

INK = "#17314a"
TEAL = "#00776e"
RUST = "#b84c22"
SLATE = "#65758b"
PALE = "#e2e8ec"
mpl.rcParams.update(
    {
        "font.size": 10.5,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": SLATE,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    }
)


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def finish(fig, filename):
    fig.savefig(
        OUT / filename, dpi=160, facecolor="white", bbox_inches="tight", pad_inches=0.22
    )
    plt.close(fig)


def contrasts():
    s = load("training")["signals"]
    rows = [
        ("nonwhole_out", "Fractional rupees sent"),
        ("device_one_min_before_receipt", "Device seen 1 min before receipt"),
        ("shared_beneficiary", "Shared beneficiary"),
        ("fast", "Forwarded within 15 min"),
        ("repeat_out", "Repeated outgoing link"),
        ("shared_device", "Shared device"),
    ]
    groups = [
        ("core", "Ring members", TEAL),
        ("settlement", "Legitimate settlement", RUST),
        ("other_excl_settlement", "Other active accounts", SLATE),
    ]
    fig, ax = plt.subplots(figsize=(10, 5.9))
    y = np.arange(len(rows))[::-1]
    ax.set_xlim(0, 111)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.grid(axis="x", color=PALE)
    for j, (k, label, color) in enumerate(groups):
        v = [100 * s[k][a] / s[k]["count"] for a, _ in rows]
        yy = y + (1 - j) * 0.23
        ax.barh(yy, v, height=0.18, color=color, label=f"{label} ({s[k]['count']:,})")
        for z, w in zip(yy, v, strict=True):
            ax.text(w + 1, z, f"{w:.1f}%", color=color, va="center", fontsize=9)
    ax.set_yticks(y, [text for _, text in rows])
    ax.set_ylim(-0.55, len(rows) - 0.45)
    ax.legend(
        ncol=3,
        loc="lower right",
        bbox_to_anchor=(1.02, 1.01),
        fontsize=9.5,
        handlelength=1.2,
        columnspacing=1.3,
    )
    finish(fig, "cohorts.png")


def days():
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True, layout="constrained")
    for idx, name in enumerate(["HI-Small", "LI-Small"]):
        r = load(name)
        x = np.arange(len(r["daily_counts"])) + 1
        counts = np.array(r["daily_counts"])
        rate = np.array(r["daily_positive"]) / counts * 100
        for ax, values in zip(axes, [counts, rate], strict=True):
            ax.plot(
                x,
                values,
                label=name,
                color=[TEAL, RUST][idx],
                marker=["o", "s"][idx],
                lw=1.8,
                markersize=4,
                linestyle=["-", "--"][idx],
            )
    for ax in axes:
        ax.set_yscale("log")
        ax.grid(axis="y", color=PALE)
        ax.axvspan(10.5, 18.45, color="#fcf2e6", zorder=-2)
        ax.set_xlim(0.55, 18.45)
        ax.set_xticks(range(1, 19))
        ax.minorticks_off()
    axes[0].set_yticks([10, 1000, 100000, 1000000], ["10", "1,000", "100,000", "1,000,000"])
    axes[0].set_title("Events per day · log scale", loc="left")
    axes[0].legend(loc="upper right", bbox_to_anchor=(1, 1.20), ncol=2)
    axes[1].set_title("Positive share of daily events · log scale", loc="left")
    axes[1].set_yticks([0.01, 0.1, 1, 10, 100])
    axes[1].yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}%"))
    axes[1].set_xlabel("September 2022 · source timestamps")
    axes[0].text(11, 3300, "Sparse tail", color=RUST, weight="bold")
    finish(fig, "ibm-days.png")


def topology():
    rows = [r for r in load("worlds") if r["split"] != "teaching"]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(1, len(rows) + 1)
    for key, label, color, marker in [
        ("history", "8 days of transfers", TEAL, "o"),
        ("day", "Last 24 hours", RUST, "s"),
    ]:
        y = [100 * r[key]["graph"]["largest_weak"] / r["accounts"] for r in rows]
        ax.plot(x, y, marker=marker, color=color, label=label, markersize=4, lw=1.4)
    for x0 in [18.5, 24.5]:
        ax.axvline(x0, ls="--", color=SLATE, lw=1)
    for x0, title in [(9.5, "Train"), (21.5, "Validation"), (27.5, "Test")]:
        ax.text(x0, 110, title, ha="center", weight="bold")
    ax.set_xticks([1, 5, 10, 15, 18, 20, 24, 26, 30])
    ax.set_xlim(0.5, 30.5)
    ax.set_ylim(0, 115)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.grid(axis="y", color=PALE)
    ax.set_xlabel("Population number")
    ax.legend(loc="lower left", ncol=2)
    finish(fig, "topology.png")


if __name__ == "__main__":
    contrasts()
    days()
    topology()
