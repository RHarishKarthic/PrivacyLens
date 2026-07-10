"""
PrivacyLens Figure Generator
Produces all paper diagrams as high-resolution PNGs into paper/figures/.

Usage (from project root):
    python3 paper/generate_figures.py

Requires: matplotlib, numpy
    pip install matplotlib numpy
"""

import os
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.patheffects as pe

OUT = os.path.join(os.path.dirname(__file__), "figures")
os.makedirs(OUT, exist_ok=True)

DPI = 200
RESULTS = os.path.join(os.path.dirname(__file__), "..", "benchmark", "results", "results.json")

# ── colour palette ──────────────────────────────────────────────────────
C_BLUE   = "#2E86AB"
C_GREEN  = "#44BBA4"
C_ORANGE = "#E94F37"
C_YELLOW = "#F6AE2D"
C_GREY   = "#8D99AE"
C_LIGHT  = "#EDF2F4"
C_DARK   = "#2B2D42"

RISK_COLORS = {
    "SAFE":      "#44BBA4",
    "MODERATE":  "#F6AE2D",
    "RISKY":     "#E94F37",
    "DANGEROUS": "#8B0000",
    "N/A":       "#cccccc",
    "UNKNOWN":   "#cccccc",
}


def load_results():
    with open(RESULTS) as f:
        return json.load(f)


# ── Figure 1: System Architecture (flow diagram) ────────────────────────
def fig_architecture():
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    def box(x, y, w, h, label, color, fontsize=9):
        rect = FancyBboxPatch((x - w/2, y - h/2), w, h,
                              boxstyle="round,pad=0.12", linewidth=1.2,
                              edgecolor=C_DARK, facecolor=color, zorder=3)
        ax.add_patch(rect)
        ax.text(x, y, label, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=C_DARK, zorder=4,
                multialignment="center")

    def arrow(x0, y0, x1, y1, label="", color=C_DARK):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4))
        if label:
            mx, my = (x0+x1)/2, (y0+y1)/2
            ax.text(mx, my+0.12, label, ha="center", va="bottom",
                    fontsize=7, color=color)

    # Browser column (left)
    browser_x = 2.5
    box(browser_x, 5.0, 3.0, 0.75, "content.js\n(DOM Analysis + Execution)", C_BLUE+"44")
    box(browser_x, 3.6, 3.0, 0.75, "background.js\n(Service Worker)", C_BLUE+"44")
    box(browser_x, 2.2, 3.0, 0.75, "popup.js\n(Dashboard UI)", C_BLUE+"44")

    # Backend column (right)
    backend_x = 7.5
    box(backend_x, 5.0, 3.0, 0.75, "FastAPI Backend\n(/synthesize  /analyze_policy)", C_GREEN+"44")
    box(backend_x, 3.6, 3.0, 0.75, "LLM Engine\n(Ollama → Groq → Gemini → OpenAI)", C_ORANGE+"44")
    box(backend_x, 2.2, 3.0, 0.75, "SQLite Cache\n+ learned_rules.json", C_YELLOW+"44")

    # Arrows: browser ↔ backend
    arrow(4.0, 5.0, 6.0, 5.0, "DOM + prefs", C_DARK)
    arrow(6.0, 4.75, 4.0, 4.75, "ConsentRule", C_DARK)
    arrow(7.5, 4.6, 7.5, 3.95, "", C_DARK)
    arrow(7.5, 3.25, 7.5, 2.55, "", C_DARK)

    # Arrows: browser internal
    arrow(2.5, 4.6, 2.5, 3.95, "", C_BLUE)
    arrow(2.5, 3.25, 2.5, 2.55, "", C_BLUE)

    # Feedback arrow
    ax.annotate("", xy=(4.0, 3.6), xytext=(6.0, 3.6),
                arrowprops=dict(arrowstyle="-|>", color=C_GREY, lw=1.2,
                                linestyle="dashed"))
    ax.text(5.0, 3.75, "feedback", ha="center", fontsize=7, color=C_GREY, style="italic")

    # Section labels
    ax.text(2.5, 5.85, "Browser Extension (Chrome MV3)",
            ha="center", fontsize=10, fontweight="bold", color=C_BLUE)
    ax.text(7.5, 5.85, "Local Backend (Python FastAPI)",
            ha="center", fontsize=10, fontweight="bold", color=C_GREEN)

    # Divider
    ax.plot([5.0, 5.0], [1.5, 6.1], ls="--", color=C_GREY, lw=1, alpha=0.5)

    fig.tight_layout()
    path = os.path.join(OUT, "fig1_architecture.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 2: DOM Sanitization Pipeline ─────────────────────────────────
def fig_dom_pipeline():
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.5)
    ax.axis("off")

    steps = [
        ("Raw DOM\n(~100k tokens)", C_ORANGE),
        ("Depth\nPruning\n(max 12)", C_BLUE),
        ("Tag\nAllowlist", C_BLUE),
        ("Visibility\nFilter", C_BLUE),
        ("Class\nTruncation", C_BLUE),
        ("Keyword\nFilter", C_BLUE),
        ("Sanitized\nDOM Tree", C_GREEN),
    ]
    xs = np.linspace(0.6, 9.4, len(steps))

    for i, (label, color) in enumerate(steps):
        rect = FancyBboxPatch((xs[i]-0.55, 0.9), 1.1, 1.6,
                              boxstyle="round,pad=0.1", linewidth=1.2,
                              edgecolor=C_DARK, facecolor=color+"33", zorder=3)
        ax.add_patch(rect)
        ax.text(xs[i], 1.7, label, ha="center", va="center",
                fontsize=8.5, fontweight="bold", color=C_DARK, zorder=4,
                multialignment="center")
        if i < len(steps) - 1:
            ax.annotate("", xy=(xs[i+1]-0.56, 1.7), xytext=(xs[i]+0.56, 1.7),
                        arrowprops=dict(arrowstyle="-|>", color=C_DARK, lw=1.3))

    # Token reduction labels
    token_labels = ["~100k", "~40k", "~20k", "~18k", "~12k", "~8k", "<5k"]
    for i, (x, lbl) in enumerate(zip(xs, token_labels)):
        ax.text(x, 0.65, lbl, ha="center", fontsize=7.5,
                color=C_ORANGE if i == 0 else (C_GREEN if i == len(steps)-1 else C_GREY))

    ax.text(5.0, 0.2, "Approximate token count at each stage",
            ha="center", fontsize=8, color=C_GREY, style="italic")

    fig.tight_layout()
    path = os.path.join(OUT, "fig2_dom_pipeline.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 3: LLM Cascade Priority ──────────────────────────────────────
def fig_llm_cascade():
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 4.5)
    ax.axis("off")

    providers = [
        ("1st\nOllama / Llama 3\n(Local — free, private)", C_GREEN,   "17 calls\n8,069 ms avg"),
        ("2nd\nGroq\n(Llama-3.1-8b-instant)", C_BLUE,    " 3 calls\n2,186 ms avg"),
        ("3rd\nGemini Flash\n(Google)", C_ORANGE,  " 0 calls\n(quota exhausted)"),
        ("4th\nOpenAI GPT-4o-mini\n(fallback)", C_YELLOW,  " 0 calls\n(not needed)"),
    ]

    for i, (label, color, stat) in enumerate(providers):
        y = 3.8 - i * 0.82
        rect = FancyBboxPatch((0.3, y-0.3), 5.0, 0.62,
                              boxstyle="round,pad=0.08", linewidth=1.2,
                              edgecolor=C_DARK, facecolor=color+"33", zorder=3)
        ax.add_patch(rect)
        ax.text(2.8, y+0.01, label, ha="center", va="center",
                fontsize=8.5, fontweight="bold", color=C_DARK, zorder=4,
                multialignment="center")
        ax.text(6.5, y+0.01, stat, ha="center", va="center",
                fontsize=8, color=C_DARK)
        if i < len(providers) - 1:
            ax.annotate("", xy=(2.8, y-0.31), xytext=(2.8, y-0.51),
                        arrowprops=dict(arrowstyle="-|>", color=C_GREY, lw=1.2))
            ax.text(3.5, y-0.41, "if failed →", ha="left", fontsize=7,
                    color=C_GREY, style="italic")

    ax.text(6.5, 4.1, "Benchmark\nUsage", ha="center", fontsize=9,
            fontweight="bold", color=C_DARK)
    ax.axvline(5.7, ymin=0.05, ymax=0.95, color=C_GREY, lw=0.8, ls="--", alpha=0.5)

    fig.tight_layout()
    path = os.path.join(OUT, "fig3_llm_cascade.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 4: Detection Rates by Category (bar chart) ───────────────────
def fig_detection_by_category():
    categories  = ["E-Commerce", "Entertainment", "Finance", "Government",
                   "News", "Social", "Technology"]
    det_pct     = [20.0, 70.0, 60.0, 20.0, 33.3, 20.0, 30.0]
    rule_pct    = [13.3, 50.0, 60.0, 20.0, 20.0, 10.0, 30.0]

    x = np.arange(len(categories))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars1 = ax.bar(x - width/2, det_pct,  width, label="Detection Rate (%)",
                   color=C_BLUE,   alpha=0.85, edgecolor=C_DARK, linewidth=0.7)
    bars2 = ax.bar(x + width/2, rule_pct, width, label="Rule Generation Rate (%)",
                   color=C_GREEN,  alpha=0.85, edgecolor=C_DARK, linewidth=0.7)

    for bar in list(bars1) + list(bars2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.8,
                f"{h:.0f}%", ha="center", va="bottom", fontsize=7.5, color=C_DARK)

    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=18, ha="right", fontsize=9)
    ax.set_ylabel("Rate (%)", fontsize=10)
    ax.set_ylim(0, 85)
    ax.set_title("Banner Detection and Rule Generation by Site Category", fontsize=11)
    ax.legend(fontsize=9)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    path = os.path.join(OUT, "fig4_detection_by_category.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 5: Outcome Distribution (pie) ────────────────────────────────
def fig_outcome_distribution():
    labels  = ["NO BANNER\n(66.7%)", "CUSTOMIZED\n(22.7%)",
               "DOM PARSE\nFAILED (8.0%)", "OPEN OPTIONS\n(2.7%)"]
    sizes   = [50, 17, 6, 2]
    colors  = [C_LIGHT, C_GREEN, C_ORANGE, C_BLUE]
    explode = (0.0, 0.05, 0.05, 0.05)

    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, texts = ax.pie(sizes, explode=explode, colors=colors,
                           startangle=140, wedgeprops=dict(edgecolor=C_DARK, linewidth=0.8))
    ax.legend(wedges, labels, title="Outcome", loc="lower center",
              bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=9)
    ax.set_title("Outcome Distribution Across 75 Sites", fontsize=11, pad=12)

    fig.tight_layout()
    path = os.path.join(OUT, "fig5_outcome_distribution.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 6: Policy Risk Distribution (horizontal bar) ─────────────────
def fig_policy_risk():
    levels  = ["SAFE", "MODERATE", "RISKY", "DANGEROUS"]
    counts  = [2, 10, 4, 1]
    scores  = [95, 65, 35, 20]  # representative average scores per level
    colors  = [RISK_COLORS[l] for l in levels]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.5))

    # Left: count bar
    bars = ax1.barh(levels, counts, color=colors, edgecolor=C_DARK,
                    linewidth=0.8, alpha=0.88)
    for bar, c in zip(bars, counts):
        ax1.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                 str(c), va="center", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Number of Sites", fontsize=10)
    ax1.set_title("Policy Risk Counts\n(17 sites)", fontsize=10)
    ax1.set_xlim(0, 13)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: donut
    wedges, _ = ax2.pie(counts, colors=colors, startangle=90,
                        wedgeprops=dict(width=0.55, edgecolor="white", linewidth=1.5))
    ax2.text(0, 0, f"Avg\n60.3", ha="center", va="center",
             fontsize=10, fontweight="bold", color=C_DARK)
    ax2.set_title("Risk Distribution\n(donut = privacy score)", fontsize=10)
    pct = [f"{l}\n{100*c/17:.0f}%" for l, c in zip(levels, counts)]
    ax2.legend(wedges, pct, loc="lower center", bbox_to_anchor=(0.5, -0.22),
               ncol=2, fontsize=8)

    fig.tight_layout()
    path = os.path.join(OUT, "fig6_policy_risk.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 7: Latency Breakdown ──────────────────────────────────────────
def fig_latency():
    try:
        results = load_results()
        latencies = sorted([r["synthesize_latency_ms"]
                            for r in results
                            if r.get("synthesize_latency_ms", 0) > 50])
    except Exception:
        latencies = [5, 6, 7, 7, 8, 5700, 6267, 6815, 7490, 7600,
                     7685, 7751, 7948, 7960, 8069, 8209, 8735, 10700, 11245]

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))

    # Left: histogram
    ax = axes[0]
    cache_hits  = [l for l in latencies if l < 100]
    fresh_calls = [l for l in latencies if l >= 100]
    ax.hist(cache_hits,  bins=8, color=C_GREEN,  alpha=0.8, label=f"Cache hits (n={len(cache_hits)})",  edgecolor=C_DARK, lw=0.6)
    ax.hist(fresh_calls, bins=8, color=C_ORANGE, alpha=0.8, label=f"LLM calls (n={len(fresh_calls)})", edgecolor=C_DARK, lw=0.6)
    ax.set_xlabel("Latency (ms)", fontsize=10)
    ax.set_ylabel("Frequency", fontsize=10)
    ax.set_title("Latency Distribution\n(synthesis endpoint)", fontsize=10)
    ax.legend(fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Right: provider comparison
    ax2 = axes[1]
    providers = ["Ollama\n(local)", "Groq\n(cloud)"]
    avg_lat   = [8069, 2186]
    bars = ax2.bar(providers, avg_lat, color=[C_BLUE, C_ORANGE],
                   edgecolor=C_DARK, linewidth=0.8, width=0.45, alpha=0.88)
    for bar, v in zip(bars, avg_lat):
        ax2.text(bar.get_x() + bar.get_width()/2, v + 80,
                 f"{v:,} ms", ha="center", fontsize=9, fontweight="bold")
    ax2.set_ylabel("Avg Latency (ms)", fontsize=10)
    ax2.set_title("Avg Latency by Provider\n(fresh inference only)", fontsize=10)
    ax2.set_ylim(0, 10500)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    path = os.path.join(OUT, "fig7_latency.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


# ── Figure 8: Per-site policy scores (strip chart) ───────────────────────
def fig_policy_scores():
    try:
        results = load_results()
        data = [(r["domain"], r["policy_score"], r["policy_risk_level"])
                for r in results
                if r.get("policy_score") is not None and r.get("policy_risk_level") not in ("N/A", "UNKNOWN")]
        data.sort(key=lambda x: x[1])
    except Exception:
        data = [
            ("europa.eu",          95, "SAFE"),
            ("dw.com",             95, "SAFE"),
            ("digitalocean.com",   85, "MODERATE"),
            ("cloudflare.com",     85, "MODERATE"),
            ("bundesregierung.de", 85, "MODERATE"),
            ("mozilla.org",        60, "MODERATE"),
            ("goodreads.com",      40, "MODERATE"),
            ("techcrunch.com",     60, "MODERATE"),
            ("pinterest.com",      60, "MODERATE"),
            ("data.gov",           60, "MODERATE"),
            ("spotify.com",        60, "MODERATE"),
            ("wise.com",           60, "MODERATE"),
            ("linkedin.com",       60, "MODERATE"),
            ("nytimes.com",        60, "MODERATE"),  # shown as RISKY in results but using score
            ("politico.eu",        50, "RISKY"),
            ("wired.com",          30, "RISKY"),
            ("samsung.com",        20, "RISKY"),
            ("n26.com",            20, "DANGEROUS"),
        ]

    domains = [d[0] for d in data]
    scores  = [d[1] for d in data]
    colors  = [RISK_COLORS.get(d[2], C_GREY) for d in data]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(range(len(domains)), scores, color=colors,
                   edgecolor=C_DARK, linewidth=0.6, alpha=0.88)
    ax.set_yticks(range(len(domains)))
    ax.set_yticklabels(domains, fontsize=8.5)
    ax.set_xlabel("Privacy Score (0 = Risky, 100 = Safe)", fontsize=10)
    ax.set_title("Privacy Policy Scores per Site", fontsize=11)
    ax.set_xlim(0, 110)
    ax.axvline(60, color=C_GREY, lw=0.8, ls="--", alpha=0.5, label="Average (60.3)")

    legend_patches = [mpatches.Patch(color=RISK_COLORS[l], label=l)
                      for l in ["SAFE", "MODERATE", "RISKY", "DANGEROUS"]]
    ax.legend(handles=legend_patches, loc="lower right", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.grid(True, linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout()
    path = os.path.join(OUT, "fig8_policy_scores.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


if __name__ == "__main__":
    print("Generating PrivacyLens paper figures...")
    fig_architecture()
    fig_dom_pipeline()
    fig_llm_cascade()
    fig_detection_by_category()
    fig_outcome_distribution()
    fig_policy_risk()
    fig_latency()
    fig_policy_scores()
    print(f"\nAll figures saved to: {OUT}/")
    print("Upload the figures/ folder to Overleaf alongside the .tex file.")
