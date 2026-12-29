#!/usr/bin/env python3
"""Generate figures/spectrum.png from data/novelty_table.json.

Usage:
  python3 figures/make_spectrum.py
"""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    novelty_path = os.path.join(root, "data", "novelty_table.json")
    out_path = os.path.join(here, "spectrum.png")

    with open(novelty_path, encoding="utf-8") as fh:
        data = json.load(fh)

    systems = [s for s in data if s != "2x2x2"]
    feng_new = {("2x4x5", 15), ("2x4x6", 15)}

    fig, ax = plt.subplots(figsize=(13.0, 7.2), dpi=160)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")

    for y, sys_name in enumerate(systems):
        d = data[sys_name]
        base_new = [k for k in d["new"] if (sys_name, k) not in feng_new]
        cor_new = [k for k in d["new"] if (sys_name, k) in feng_new]

        ax.scatter(d["prior"], [y] * len(d["prior"]), marker="s", s=44, c="#cbc9c2", lw=0, zorder=2)
        if base_new:
            ax.scatter(base_new, [y] * len(base_new), marker="s", s=60, c="#1f6fd6", lw=0, zorder=3)
        if cor_new:
            ax.scatter(cor_new, [y] * len(cor_new), marker="D", s=48, c="#0e9f9a", lw=0, zorder=3)
        if d["impossible"]:
            ax.scatter(d["impossible"], [y] * len(d["impossible"]), marker="x", s=54, c="#e05626", lw=2.2, zorder=4)
        if d["open"]:
            ax.scatter(
                d["open"], [y] * len(d["open"]),
                marker="o", s=48, facecolors="none", edgecolors="#111111", lw=1.4, zorder=4,
            )

    handles = [
        Line2D([], [], ls="", marker="s", ms=7, c="#cbc9c2", label="published / prior closure"),
        Line2D([], [], ls="", marker="s", ms=8, c="#1f6fd6", label="new base witness (34)"),
        Line2D([], [], ls="", marker="D", ms=6.8, c="#0e9f9a", label="new Feng direct-sum corollary (2)"),
        Line2D([], [], ls="", marker="x", ms=8, mew=2.2, c="#e05626", label="proved impossible"),
        Line2D([], [], ls="", marker="o", ms=7, mfc="none", c="#111111", mew=1.4, label="open (2x3x3x3: 11, 13)"),
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.48, -0.09),
        ncol=3,
        frameon=False,
        fontsize=9.5,
        columnspacing=1.6,
        handletextpad=0.5,
    )

    ax.set_yticks(range(len(systems)), [s.replace("x", " x ") for s in systems])
    ax.invert_yaxis()
    ax.set_xlim(4.8, 51.2)
    ax.set_xticks(range(6, 51, 2))
    ax.set_xlabel("Number of product states k (range shown: minimum f_m to D - 4)", fontsize=10.5, labelpad=6)
    ax.grid(axis="x", color="#e6e5e0", lw=0.6, zorder=1)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(length=0, labelsize=9.5)
    ax.set_title(
        "Multipartite Unextendible Product Basis Cardinality Spectra (17 Small Systems)",
        loc="left",
        fontsize=12.5,
        pad=10,
        fontweight="bold",
        color="#1a1a1a",
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=160, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print(f"Wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
