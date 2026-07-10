"""
PrivacyLens Benchmark Analyzer
Reads results/results.json and prints:
  - Per-category detection and success rates
  - Provider comparison (from backend logs)
  - Policy risk distribution
  - Summary stats for the LaTeX paper

Usage:
    python -m benchmark.analyze_results
"""

import json
import os
import sys
from collections import defaultdict

RESULTS_PATH = os.path.join(os.path.dirname(__file__), "results", "results.json")
LOGS_PATH = os.path.join(os.path.dirname(__file__), "..", "backend", "logs", "privacylens.log")


def load_results():
    with open(RESULTS_PATH) as f:
        return json.load(f)


def load_provider_data():
    """Parse structured log lines to extract provider usage and latency."""
    provider_stats = defaultdict(lambda: {"calls": 0, "latency_sum": 0.0})
    if not os.path.exists(LOGS_PATH):
        return provider_stats
    with open(LOGS_PATH) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if rec.get("event_type") == "synthesize" and not rec.get("cache_hit"):
                    p = rec.get("provider", "unknown")
                    provider_stats[p]["calls"] += 1
                    provider_stats[p]["latency_sum"] += rec.get("latency_ms", 0.0)
            except Exception:
                pass
    return provider_stats


def percent(n, d):
    return f"{100.0 * n / d:.1f}" if d > 0 else "0.0"


def analyze(results):
    total = len(results)

    # --- Overall ---
    detected = [r for r in results if r["banner_detected"]]
    successful = [r for r in results if r["outcome"] in ("CUSTOMIZED", "REJECT_ALL", "OPEN_OPTIONS")]
    errors = [r for r in results if r["error"]]
    timeouts = [r for r in results if r["error"] == "page_timeout"]

    det_rate = 100.0 * len(detected) / total if total else 0
    suc_rate = 100.0 * len(successful) / total if total else 0

    print("\n" + "="*60)
    print("PRIVACYLENS BENCHMARK RESULTS")
    print("="*60)
    print(f"Total sites:          {total}")
    print(f"Banners detected:     {len(detected)}  ({det_rate:.1f}%)")
    print(f"Rules generated:      {len(successful)}  ({suc_rate:.1f}%)")
    print(f"Errors:               {len(errors)}")
    print(f"  of which timeouts:  {len(timeouts)}")

    latencies = [r["synthesize_latency_ms"] for r in successful if r["synthesize_latency_ms"] > 0]
    if latencies:
        latencies.sort()
        p50 = latencies[len(latencies)//2]
        p95 = latencies[int(len(latencies)*0.95)]
        avg = sum(latencies)/len(latencies)
        print(f"Latency (synthesize): avg={avg:.0f}ms  p50={p50:.0f}ms  p95={p95:.0f}ms")

    avg_conf = sum(r["confidence"] for r in successful)/len(successful) if successful else 0
    print(f"Avg confidence:       {avg_conf:.3f}")

    # --- Per-category ---
    categories = defaultdict(lambda: {"total": 0, "detected": 0, "success": 0})
    for r in results:
        cat = r["category"]
        categories[cat]["total"] += 1
        if r["banner_detected"]:
            categories[cat]["detected"] += 1
        if r["outcome"] in ("CUSTOMIZED", "REJECT_ALL", "OPEN_OPTIONS"):
            categories[cat]["success"] += 1

    print("\n--- Per-Category Table (LaTeX) ---")
    print(r"\begin{table}[t]")
    print(r"\centering")
    print(r"\caption{Benchmark Results by Site Category}")
    print(r"\label{tab:results_category}")
    print(r"\begin{tabular}{lrrrr}")
    print(r"\hline")
    print(r"\textbf{Category} & \textbf{Sites} & \textbf{Det.} & \textbf{Det.\%} & \textbf{Rule\%} \\")
    print(r"\hline")
    for cat in sorted(categories):
        d = categories[cat]
        n = d["total"]
        det = d["detected"]
        suc = d["success"]
        print(f"{cat} & {n} & {det} & {percent(det,n)}\\% & {percent(suc,n)}\\% \\\\")
    print(r"\hline")
    print(f"\\textbf{{Total}} & {total} & {len(detected)} & {det_rate:.1f}\\% & {suc_rate:.1f}\\% \\\\")
    print(r"\hline")
    print(r"\end{tabular}")
    print(r"\end{table}")

    # --- Outcome distribution ---
    outcome_counts = defaultdict(int)
    for r in results:
        outcome_counts[r["outcome"]] += 1

    print("\n--- Outcome Distribution ---")
    for k, v in sorted(outcome_counts.items(), key=lambda x: -x[1]):
        print(f"  {k:<20}  {v:3d}  ({percent(v,total)}%)")

    # --- Detection method ---
    method_counts = defaultdict(int)
    for r in detected:
        method_counts[r["detection_method"]] += 1
    print("\n--- Detection Method ---")
    for k, v in sorted(method_counts.items(), key=lambda x: -x[1]):
        print(f"  {k:<15}  {v:3d}  ({percent(v,len(detected))}%)")

    # --- Policy risk ---
    risk_counts = defaultdict(int)
    policy_sites = [r for r in results if r["policy_risk_level"] not in ("N/A", "UNKNOWN", None)]
    for r in policy_sites:
        risk_counts[r["policy_risk_level"]] += 1

    print(f"\n--- Policy Risk Distribution ({len(policy_sites)} sites with policy) ---")
    for level in ["SAFE", "MODERATE", "RISKY", "DANGEROUS"]:
        v = risk_counts[level]
        print(f"  {level:<12}  {v:3d}  ({percent(v,len(policy_sites))}%)")

    pol_scores = [r["policy_score"] for r in policy_sites if r["policy_score"] is not None]
    if pol_scores:
        print(f"  Avg score: {sum(pol_scores)/len(pol_scores):.1f}/100")

    print("\n--- Policy Risk Table (LaTeX) ---")
    print(r"\begin{table}[t]")
    print(r"\centering")
    print(r"\caption{Privacy Policy Risk Distribution Across Benchmark Sites}")
    print(r"\label{tab:policy_risk}")
    print(r"\begin{tabular}{lrr}")
    print(r"\hline")
    print(r"\textbf{Risk Level} & \textbf{Count} & \textbf{Percentage} \\")
    print(r"\hline")
    for level in ["SAFE", "MODERATE", "RISKY", "DANGEROUS"]:
        v = risk_counts[level]
        print(f"{level} & {v} & {percent(v, len(policy_sites))}\\% \\\\")
    print(r"\hline")
    print(f"Total & {len(policy_sites)} & 100.0\\% \\\\")
    print(r"\hline")
    print(r"\end{tabular}")
    print(r"\end{table}")

    # --- Provider stats from logs ---
    provider_stats = load_provider_data()
    if provider_stats:
        print("\n--- Provider Usage Table (LaTeX) ---")
        print(r"\begin{table}[t]")
        print(r"\centering")
        print(r"\caption{LLM Provider Usage and Average Latency}")
        print(r"\label{tab:providers}")
        print(r"\begin{tabular}{lrr}")
        print(r"\hline")
        print(r"\textbf{Provider} & \textbf{Calls} & \textbf{Avg Latency (ms)} \\")
        print(r"\hline")
        total_calls = sum(v["calls"] for v in provider_stats.values())
        for p in ["ollama", "openai", "gemini", "groq"]:
            if p in provider_stats:
                v = provider_stats[p]
                avg_lat = v["latency_sum"] / v["calls"] if v["calls"] else 0
                print(f"{p.capitalize()} & {v['calls']} & {avg_lat:.0f} \\\\")
        print(r"\hline")
        print(f"Total & {total_calls} & -- \\\\")
        print(r"\hline")
        print(r"\end{tabular}")
        print(r"\end{table}")

    # --- Confidence calibration effect ---
    empty_sel_sites = [r for r in successful if r.get("empty_selectors", 0) > 0]
    clean_sites = [r for r in successful if r.get("empty_selectors", 0) == 0]
    if empty_sel_sites and clean_sites:
        print(f"\n--- Confidence Calibration ---")
        avg_empty = sum(r["confidence"] for r in empty_sel_sites)/len(empty_sel_sites)
        avg_clean = sum(r["confidence"] for r in clean_sites)/len(clean_sites)
        print(f"  Sites with empty selectors: {len(empty_sel_sites)}  avg_conf={avg_empty:.3f}")
        print(f"  Sites with full selectors:  {len(clean_sites)}  avg_conf={avg_clean:.3f}")

    return {
        "total": total,
        "detected": len(detected),
        "det_rate": det_rate,
        "success": len(successful),
        "suc_rate": suc_rate,
        "avg_conf": avg_conf,
        "latencies": latencies,
        "outcome_counts": dict(outcome_counts),
        "risk_counts": dict(risk_counts),
        "policy_count": len(policy_sites),
        "pol_scores": pol_scores,
        "categories": {k: dict(v) for k, v in categories.items()},
        "provider_stats": {k: dict(v) for k, v in provider_stats.items()},
    }


if __name__ == "__main__":
    if not os.path.exists(RESULTS_PATH):
        print(f"No results file found at {RESULTS_PATH}")
        print("Run the benchmark first: python -m benchmark.run_benchmark")
        sys.exit(1)
    results = load_results()
    analyze(results)
