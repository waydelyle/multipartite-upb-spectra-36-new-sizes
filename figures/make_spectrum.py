#!/usr/bin/env python3
"""Generate figures/spectrum.png from data/novelty_table.json.

Usage:
  python3 figures/make_spectrum.py
  python3 figures/make_spectrum.py --check-only
  python3 figures/make_spectrum.py --output-dir /path/to/external/dir
  python3 figures/make_spectrum.py --selftest
"""
import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import io
import os
import shutil
import struct
import subprocess
import tempfile
import zlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

_HERE = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_ROOT = os.path.dirname(_HERE)
_VERIF_DIR = os.path.join(_DEFAULT_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import (
    CANONICAL_SPECTRUM_PNG_SHA256,
    MAX_PNG_BYTES,
    load_strict_json,
    plan_and_bind_output_dir,
    python_subprocess_flags,
    require,
    resolve_safe_path,
    validate_novelty_table,
    validate_png_bytes,
    validate_release_integrity,
)


def render_spectrum_png(data):
    """Render the spectrum chart from validated novelty_table data into PNG bytes."""
    validate_novelty_table(data)

    systems = [s for s in data if s != "2x2x2"]
    feng_new = {("2x4x5", 15), ("2x4x6", 15)}

    fig, ax = plt.subplots(figsize=(13.0, 7.2), dpi=160)
    try:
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
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", pad_inches=0.18)
        return buf.getvalue()
    finally:
        plt.close(fig)


def _png_chunk(ctype, payload):
    crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", crc)


def _run_selftest(repo_root):
    root = resolve_safe_path(repo_root, expect="dir")
    script_path = resolve_safe_path(os.path.join(root, "figures", "make_spectrum.py"), expect="file")

    # 1. Structural PNG validator negative checks
    valid_ihdr_gray = _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    valid_idat_gray = _png_chunk(b"IDAT", zlib.compress(b"\x00\x7f"))
    valid_iend = _png_chunk(b"IEND", b"")
    minimal_gray = b"\x89PNG\r\n\x1a\n" + valid_ihdr_gray + valid_idat_gray + valid_iend
    validate_png_bytes(minimal_gray, require_pillow=True)

    bad_png_cases = [
        ("bad_magic", b"NOTAPNG\n" + valid_ihdr_gray + valid_idat_gray + valid_iend),
        ("trailing_after_iend", minimal_gray + b"X"),
        ("plte_on_grayscale", b"\x89PNG\r\n\x1a\n" + valid_ihdr_gray + _png_chunk(b"PLTE", b"\x00\x00\x00") + valid_idat_gray + valid_iend),
        ("unknown_critical", b"\x89PNG\r\n\x1a\n" + valid_ihdr_gray + _png_chunk(b"AbCd", b"") + valid_idat_gray + valid_iend),
        ("bad_filter_byte", b"\x89PNG\r\n\x1a\n" + valid_ihdr_gray + _png_chunk(b"IDAT", zlib.compress(b"\x09\x7f")) + valid_iend),
        ("non_contiguous_idat", b"\x89PNG\r\n\x1a\n" + valid_ihdr_gray + _png_chunk(b"IDAT", zlib.compress(b"\x00\x7f")[:4]) + _png_chunk(b"tEXt", b"a\x00b") + _png_chunk(b"IDAT", zlib.compress(b"\x00\x7f")[4:]) + valid_iend),
    ]
    for label, blob in bad_png_cases:
        rejected = False
        try:
            validate_png_bytes(blob, require_pillow=True)
        except ValueError:
            rejected = True
        require(rejected, f"selftest PNG negative case failed to reject: {label}")

    # 2. Subprocess CLI checks preserving -B and -O/-OO flags
    py_cmd = [sys.executable] + python_subprocess_flags() + [script_path, "--repo-root", root]
    res_check = subprocess.run(py_cmd + ["--check-only"], capture_output=True, text=True)
    require(res_check.returncode == 0, f"selftest --check-only failed: {res_check.stderr}")

    tmp = tempfile.mkdtemp(prefix="upb_fig_selftest_")
    try:
        # Valid external output dir (including nested pending tail creation)
        ext_dir = os.path.join(tmp, "out", "nested")
        res_ext = subprocess.run(py_cmd + ["--output-dir", ext_dir], capture_output=True, text=True)
        require(res_ext.returncode == 0, f"selftest external --output-dir failed: {res_ext.stderr}")
        out_png = os.path.join(ext_dir, "spectrum.png")
        require(os.path.isfile(out_png), "selftest external PNG not written")
        with open(out_png, "rb") as fh:
            out_bytes = fh.read()
        require(
            hashlib.sha256(out_bytes).hexdigest() == CANONICAL_SPECTRUM_PNG_SHA256,
            "selftest external PNG digest mismatch",
        )

        # Reject existing external .git, .GIT, .git/sub, symlink dir, and hardlink to protected repo file
        ext_git = os.path.join(tmp, ".git")
        os.mkdir(ext_git)
        ext_git_sub = os.path.join(ext_git, "sub")
        os.mkdir(ext_git_sub)
        ext_upper_git_base = os.path.join(tmp, "upper_case")
        os.mkdir(ext_upper_git_base)
        ext_upper_git = os.path.join(ext_upper_git_base, ".GIT")
        os.mkdir(ext_upper_git)
        sym_dir = os.path.join(tmp, "sym_out")
        os.symlink(ext_dir, sym_dir)
        hardlink_dir = os.path.join(tmp, "hl_out")
        os.mkdir(hardlink_dir)
        os.link(os.path.join(root, "README.md"), os.path.join(hardlink_dir, "spectrum.png"))

        for bad_target in (
            ext_git,
            ext_git_sub,
            ext_upper_git,
            sym_dir,
            hardlink_dir,
            os.path.join(root, "data"),
            os.path.join(root, "figures", "sub"),
        ):
            res_bad = subprocess.run(py_cmd + ["-o", bad_target], capture_output=True, text=True)
            require(res_bad.returncode != 0, f"selftest failed to reject bad target: {bad_target}")
        require(not os.path.exists(os.path.join(ext_git, "spectrum.png")), "selftest wrote into external .git")
        require(not os.path.exists(os.path.join(ext_git_sub, "spectrum.png")), "selftest wrote into external .git/sub")
        require(not os.path.exists(os.path.join(ext_upper_git, "spectrum.png")), "selftest wrote into external .GIT")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("make_spectrum selftest PASS")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate and validate figures/spectrum.png")
    parser.add_argument("--repo-root", default=_DEFAULT_ROOT, help="Repository root directory")
    parser.add_argument("-o", "--output-dir", default=None, help="Output directory (defaults to <repo-root>/figures)")
    parser.add_argument("--check-only", action="store_true", help="Validate inputs and rendered PNG without writing")
    parser.add_argument("--selftest", action="store_true", help="Run isolated self-tests and exit")
    args = parser.parse_args(argv)

    if args.selftest:
        try:
            _run_selftest(args.repo_root)
            return 0
        except (OSError, ValueError) as exc:
            print(f"FAIL make_spectrum selftest: {exc}", file=sys.stderr)
            return 1

    try:
        root = resolve_safe_path(args.repo_root, expect="dir")
    except (OSError, ValueError) as exc:
        print(f"FAIL invalid --repo-root: {exc}", file=sys.stderr)
        return 1

    raw_out_dir = os.path.join(root, "figures") if args.output_dir is None else args.output_dir

    # Step 1: Validate and dir_fd-bind output directory BEFORE preflight and rendering
    try:
        plan = plan_and_bind_output_dir(
            raw_out_dir,
            repo_root=root,
            canonical_rel_dir="figures",
            target_filename="spectrum.png",
        )
    except (OSError, ValueError) as exc:
        print(f"FAIL unsafe output directory: {exc}", file=sys.stderr)
        return 1

    with plan:
        try:
            # Step 2: Single-read preflight on canonical inputs and release integrity
            bytes_cache = {}
            allow_missing_png = (not args.check_only) and plan.is_canonical
            novelty_rel = "data/novelty_table.json"
            data = load_strict_json(
                os.path.join(root, novelty_rel),
                require_trailing_lf=False,
                allow_floats=False,
                bytes_cache=bytes_cache,
                cache_key=novelty_rel,
            )
            validate_novelty_table(data)
            validate_release_integrity(
                root,
                bytes_cache=bytes_cache,
                allow_missing_canonical_png=allow_missing_png,
                require_pillow_for_png=True,
            )

            # Step 3: Render in memory, validate PNG structure + Pillow, verify canonical SHA-256
            png_bytes = render_spectrum_png(data)
            png_info = validate_png_bytes(
                png_bytes,
                max_bytes=MAX_PNG_BYTES,
                require_pillow=True,
            )
            digest = hashlib.sha256(png_bytes).hexdigest()
            require(
                digest == CANONICAL_SPECTRUM_PNG_SHA256,
                f"Rendered PNG SHA-256 mismatch: expected {CANONICAL_SPECTRUM_PNG_SHA256}, got {digest}",
            )

            # Step 4: Check-only or atomic dir_fd publication
            plan.verify_bound_ancestor()
            if args.check_only:
                print(
                    f"CHECK PASS: {plan.display_path} "
                    f"({png_info['width']}x{png_info['height']}, {len(png_bytes)} bytes, sha256={digest})"
                )
                return 0

            plan.publish_bytes_atomic(png_bytes)
            print(f"Wrote {plan.display_path} ({len(png_bytes)} bytes, sha256={digest})")
            return 0
        except (OSError, ValueError) as exc:
            print(f"FAIL make_spectrum: {exc}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    sys.exit(main())
