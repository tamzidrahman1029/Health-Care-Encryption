import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent

NAVY = "#17324D"
TEAL = "#1F7A8C"
AMBER = "#D98E04"
RED = "#B23A48"
GRAY = "#5C677D"
LIGHT_BLUE = "#EAF2F8"
LIGHT_ORANGE = "#FFF4E0"
LIGHT_GREEN = "#E8F5F1"
LIGHT_PURPLE = "#F2ECF7"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 9.5,
        "axes.labelsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#444444",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def rounded_box(ax, x, y, w, h, face, edge, lw=1.2, radius=0.08, z=2):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        linewidth=lw,
        edgecolor=edge,
        facecolor=face,
        zorder=z,
    )
    ax.add_patch(patch)
    return patch


def arrow(ax, start, end, color, style="-", lw=1.6, rad=0.0, z=3):
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=13,
        linewidth=lw,
        linestyle=style,
        color=color,
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=0,
        shrinkB=0,
        zorder=z,
    )
    ax.add_patch(patch)


def architecture():
    fig, ax = plt.subplots(figsize=(10.6, 4.55))
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 4.55)
    ax.axis("off")

    rounded_box(ax, 0.15, 0.22, 2.60, 4.05, LIGHT_BLUE, NAVY, lw=1.4, radius=0.10)
    ax.text(1.45, 4.06, "Hospital A (Sender)", ha="center", va="center", fontsize=10.5, fontweight="bold", color=NAVY)

    rounded_box(ax, 3.50, 2.90, 3.60, 1.37, LIGHT_ORANGE, AMBER, lw=1.4, radius=0.10)
    ax.text(5.30, 4.08, "Blockchain Layer — EHRStorage", ha="center", va="center", fontsize=10.0, fontweight="bold", color="#8A5A00")
    ax.text(
        3.68,
        3.72,
        "• On-chain metadata: patientId, fileRef, SHA-256, hospital, time\n"
        "• accessPermissions[patientId][requester] mapping\n"
        "• addRecord / grantAccess / revokeAccess / getRecords\n"
        "• Events: RecordAdded, AccessGranted, AccessRevoked",
        ha="left",
        va="top",
        fontsize=7.9,
        color="#3D2A00",
        linespacing=1.38,
    )

    rounded_box(ax, 3.50, 0.22, 3.60, 1.92, LIGHT_GREEN, TEAL, lw=1.4, radius=0.10)
    ax.text(5.30, 1.95, "Off-Chain Object Storage", ha="center", va="center", fontsize=10.0, fontweight="bold", color="#0D5B66")
    ax.text(
        3.68,
        1.68,
        "• Stores only ciphertext N || C (AES-256-GCM)\n"
        "• Returns an opaque object reference (URL)\n"
        "• IPFS-compatible: replace URL with CID in fileRef\n"
        "• Prototype: local FastAPI object store (port 9000)\n"
        "• No plaintext EHR and no wrapped key are stored",
        ha="left",
        va="top",
        fontsize=8.1,
        color="#123F45",
        linespacing=1.42,
    )

    rounded_box(ax, 7.85, 0.22, 2.60, 4.05, LIGHT_PURPLE, "#5B3E7A", lw=1.4, radius=0.10)
    ax.text(9.15, 4.06, "Hospital B (Receiver)", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#4B2E69")

    a_lines = [
        ("1", "Generate AES-256 key K,\n96-bit nonce N"),
        ("2", "C = AES-GCM$_K$(N, M)\nh = SHA-256(N || C)"),
        ("3", "P = HybridWrap(PK$_B$, K)\n[1,214 B package]"),
        ("4", "Upload N || C to object storage"),
        ("5", "addRecord(pid, fileRef, h)\ngrantAccess(pid, B)"),
    ]
    y = 3.55
    for num, text in a_lines:
        ax.text(0.34, y, num, ha="center", va="center", fontsize=8.2, fontweight="bold", color="white",
                bbox=dict(boxstyle="circle,pad=0.23", facecolor=NAVY, edgecolor="none"))
        ax.text(0.55, y, text, ha="left", va="center", fontsize=7.9, color="#1B2A38", linespacing=1.25)
        y -= 0.66

    b_lines = [
        ("6", "getRecords(pid) with on-chain access check"),
        ("7", "Check h = SHA-256(downloaded N || C)"),
        ("8", "K = HybridUnwrap(SK$_B$, P)\nrequires P-256 + ML-KEM-768 keys"),
        ("9", "M = AES-GCM$_K^{-1}$(N, C);\nreject on tag failure"),
    ]
    y = 3.57
    for num, text in b_lines:
        ax.text(8.03, y, num, ha="center", va="center", fontsize=8.0, fontweight="bold", color="white",
                bbox=dict(boxstyle="circle,pad=0.23", facecolor="#5B3E7A", edgecolor="none"))
        ax.text(8.23, y, text, ha="left", va="center", fontsize=7.8, color="#2B1B3A", linespacing=1.25)
        y -= 0.82

    arrow(ax, (2.75, 3.68), (3.50, 3.68), AMBER)
    ax.text(3.125, 3.80, "addRecord\ngrantAccess", ha="center", va="bottom", fontsize=6.9, color="#8A5A00", linespacing=1.1)

    arrow(ax, (7.10, 3.68), (7.85, 3.68), AMBER)
    ax.text(7.475, 3.80, "getRecords", ha="center", va="bottom", fontsize=6.9, color="#8A5A00")

    arrow(ax, (2.75, 1.18), (3.50, 1.18), TEAL)
    ax.text(3.125, 1.30, "PUT\nN || C", ha="center", va="bottom", fontsize=6.9, color="#0D5B66", linespacing=1.1)

    arrow(ax, (7.10, 1.18), (7.85, 1.18), TEAL)
    ax.text(7.475, 1.30, "GET\nN || C", ha="center", va="bottom", fontsize=6.9, color="#0D5B66", linespacing=1.1)

    arrow(ax, (2.75, 2.48), (7.85, 2.48), RED, style="--", lw=1.8)
    ax.text(5.30, 2.64, "Hybrid key package P delivered via authenticated channel (out of band)", ha="center", va="center",
            fontsize=7.8, color=RED, bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="none"))
    ax.text(5.30, 2.33, "Prototype: in-memory handoff; no payload or key material on-chain", ha="center", va="center",
            fontsize=6.9, color="#7A2A35")

    ax.text(0.15, 0.04, "Solid teal: off-chain ciphertext flow.  Amber: on-chain metadata and access-control flow.  Dashed red: wrapped-key delivery (needs an authenticated channel in deployment).",
            ha="left", va="bottom", fontsize=7.2, color="#4A4A4A")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.03)
    fig.savefig(OUT_DIR / "architecture.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def crypto_plot():
    with open(ROOT / "benchmarks" / "results" / "crypto_benchmark_summary.json", encoding="utf-8") as f:
        data = json.load(f)

    schemes = ["ECC-P256", "ML-KEM-768", "Hybrid-ECC-MLKEM768"]
    labels = ["ECC P-256", "ML-KEM-768", "Hybrid\n(P-256 + ML-KEM-768)"]
    protect_mean = [data[s]["total_protect_e2e"]["mean_ms"] for s in schemes]
    protect_med = [data[s]["total_protect_e2e"]["median_ms"] for s in schemes]
    protect_sd = [data[s]["total_protect_e2e"]["std_ms"] for s in schemes]
    recover_mean = [data[s]["total_recover_e2e"]["mean_ms"] for s in schemes]
    recover_med = [data[s]["total_recover_e2e"]["median_ms"] for s in schemes]
    recover_sd = [data[s]["total_recover_e2e"]["std_ms"] for s in schemes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.3, 2.95), gridspec_kw={"width_ratios": [1.35, 1.0]})

    x = [0, 1, 2]
    width = 0.36
    b1 = ax1.bar([i - width / 2 for i in x], protect_mean, width, yerr=protect_sd, capsize=3.5,
                 color=NAVY, edgecolor="white", linewidth=0.6, label="Protect (wrap)", error_kw={"elinewidth": 1.0, "ecolor": "#333333"})
    b2 = ax1.bar([i + width / 2 for i in x], recover_mean, width, yerr=recover_sd, capsize=3.5,
                 color=TEAL, edgecolor="white", linewidth=0.6, label="Recover (unwrap)", error_kw={"elinewidth": 1.0, "ecolor": "#333333"})
    for bars, values, sds in ((b1, protect_mean, protect_sd), (b2, recover_mean, recover_sd)):
        for bar, value, sd in zip(bars, values, sds):
            ax1.text(bar.get_x() + bar.get_width() / 2, value + sd + 0.04, f"{value:.3f}", ha="center", va="bottom", fontsize=7.4, color="#222222")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8)
    ax1.set_ylabel("Mean time (ms)")
    ax1.set_ylim(0, 2.75)
    ax1.set_title("(a) End-to-end key protection and recovery")
    ax1.legend(loc="upper left", frameon=False)
    ax1.grid(axis="y", linestyle=":", linewidth=0.6, alpha=0.55)
    ax1.set_axisbelow(True)

    hybrid = data["Hybrid-ECC-MLKEM768"]
    prot_components = [
        ("Key gen.", hybrid["key_generation"]["mean_ms"], NAVY),
        ("Encaps.", hybrid["encapsulation"]["mean_ms"], TEAL),
        ("KDF", hybrid["kdf"]["mean_ms"], AMBER),
        ("Wrap", hybrid["wrap"]["mean_ms"], GRAY),
    ]
    rec_components = [
        ("Decaps.", hybrid["decapsulation"]["mean_ms"], TEAL),
        ("KDF", hybrid["recover_kdf"]["mean_ms"], AMBER),
        ("Unwrap", hybrid["unwrap"]["mean_ms"], GRAY),
    ]
    bottoms = [0.0, 0.0]
    xs = [0.0, 1.0]
    for label, value, color in prot_components:
        ax2.bar(xs[0], value, 0.54, bottom=bottoms[0], color=color, edgecolor="white", linewidth=0.6)
        bottoms[0] += value
    for label, value, color in rec_components:
        ax2.bar(xs[1], value, 0.54, bottom=bottoms[1], color=color, edgecolor="white", linewidth=0.6)
        bottoms[1] += value
    e2e = [hybrid["total_protect_e2e"]["mean_ms"], hybrid["total_recover_e2e"]["mean_ms"]]
    ax2.scatter(xs, e2e, marker="D", s=34, color=RED, zorder=5, label="Measured E2E")
    ax2.hlines([protect_mean[2], recover_mean[2]], [-0.39, 0.61], [-0.39 + 0.78, 0.61 + 0.78], colors=RED, linestyles="--", linewidth=1.0)
    for xi, comp_sum, end in zip(xs, bottoms, e2e):
        ax2.text(xi, max(comp_sum, end) + 0.11, f"Σ = {comp_sum:.3f}\nE2E = {end:.3f}", ha="center", va="bottom", fontsize=7.2, color="#222222")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["Protect", "Recover"])
    ax2.set_ylabel("Mean time (ms)")
    ax2.set_ylim(0, 2.35)
    ax2.set_xlim(-0.55, 1.55)
    ax2.set_title("(b) Hybrid stage sums vs. measured E2E")
    ax2.grid(axis="y", linestyle=":", linewidth=0.6, alpha=0.55)
    ax2.set_axisbelow(True)

    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    handles = [
        Patch(facecolor=NAVY, label="Key generation"),
        Patch(facecolor=TEAL, label="Encapsulation / decapsulation"),
        Patch(facecolor=AMBER, label="HKDF"),
        Patch(facecolor=GRAY, label="AES-GCM wrap / unwrap"),
        Line2D([0], [0], marker="D", color=RED, linestyle="None", markersize=5, label="Measured E2E"),
    ]
    ax2.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False, handlelength=1.2, columnspacing=1.0, fontsize=7.1)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "crypto_timings.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "crypto_timings.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def scaling_plot():
    with open(ROOT / "benchmarks" / "results" / "multi_hospital_results.json", encoding="utf-8") as f:
        data = json.load(f)

    crypto = data["crypto_only"]
    onchain = data["onchain"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.3, 2.95))

    hc = [r["hospitals"] for r in crypto]
    tc = [r["throughput_transfers_per_s"] for r in crypto]
    ho = [r["hospitals"] for r in onchain]
    to = [r["throughput_transfers_per_s"] for r in onchain]

    ax1.plot(hc, tc, marker="o", color=TEAL, linewidth=1.8, markersize=5.5, label="Crypto-only")
    ax1.plot(ho, to, marker="s", color=AMBER, linewidth=1.8, markersize=5.5, label="On-chain workflow")
    ax1.set_yscale("log")
    ax1.set_xticks([2, 4, 8, 16])
    ax1.set_xticklabels(["2", "4", "8", "16"])
    ax1.set_xlim(1.3, 17.0)
    ax1.set_ylim(2.5, 3000)
    ax1.set_xlabel("Number of hospitals H")
    ax1.set_ylabel("Throughput (transfers/s, log scale)")
    ax1.set_title("(a) Throughput scaling")
    ax1.grid(True, which="both", linestyle=":", linewidth=0.55, alpha=0.5)
    ax1.set_axisbelow(True)
    ax1.legend(loc="center right", frameon=False)
    for x, y in zip(hc, tc):
        ax1.annotate(f"{y:,.0f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.2, color=TEAL)
    for x, y in zip(ho, to):
        ax1.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.2, color="#9A6500")

    hvals = [r["hospitals"] for r in onchain]
    chain_write = [r["chain_write_mean_ms"] for r in onchain]
    chain_read = [r["chain_read_mean_ms"] for r in onchain]
    other = [r["e2e_mean_ms"] - r["chain_write_mean_ms"] - r["chain_read_mean_ms"] for r in onchain]
    total = [r["e2e_mean_ms"] for r in onchain]
    xpos = range(len(hvals))
    ax2.bar(xpos, chain_write, 0.56, color=AMBER, edgecolor="white", linewidth=0.6, label="Chain write")
    ax2.bar(xpos, chain_read, 0.56, bottom=chain_write, color=TEAL, edgecolor="white", linewidth=0.6, label="Chain read")
    bottom2 = [a + b for a, b in zip(chain_write, chain_read)]
    ax2.bar(xpos, other, 0.56, bottom=bottom2, color=GRAY, edgecolor="white", linewidth=0.6, label="Crypto, storage, verify")
    for i, value in enumerate(total):
        ax2.text(i, value + 30, f"{value:.0f} ms", ha="center", va="bottom", fontsize=7.4, color="#222222")
    ax2.set_xticks(list(xpos))
    ax2.set_xticklabels([str(h) for h in hvals])
    ax2.set_xlabel("Number of hospitals H")
    ax2.set_ylabel("Mean E2E latency (ms)")
    ax2.set_ylim(0, 1480)
    ax2.set_title("(b) On-chain latency composition")
    ax2.legend(loc="upper left", frameon=False, fontsize=7.2)
    ax2.grid(axis="y", linestyle=":", linewidth=0.55, alpha=0.5)
    ax2.set_axisbelow(True)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "multi_hospital_scaling.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "multi_hospital_scaling.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    crypto_plot()
    scaling_plot()
    print("Generated architecture.pdf, crypto_timings.pdf, multi_hospital_scaling.pdf")
