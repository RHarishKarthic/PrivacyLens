"""
PrivacyLens Benchmark Runner
Visits each site with Playwright, extracts banner DOM, calls the backend API,
and records structured results to results/results.json and results/results.csv.

Usage:
    cd PrivacyLens-main
    python -m benchmark.run_benchmark
"""

import sys
import os
import json
import time
import csv
import re
import requests as req_lib
from datetime import datetime, timezone
from urllib.parse import urlparse

# Add backend to path so we can import schemas
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from schemas import DOMNode, UserPreferences

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
except ImportError:
    print("ERROR: playwright not installed. Run: pip install playwright && playwright install chromium")
    sys.exit(1)

from benchmark.sites import SITES

BACKEND = "http://127.0.0.1:8000"
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# Default prefs: reject everything (privacy-maximising)
DEFAULT_PREFS = {"marketing": False, "analytics": False, "functional": False, "data_sale": False}

BANNER_KEYWORDS = re.compile(
    r"cookie|consent|gdpr|ccpa|privacy|tracking|accept|reject|manage preferences",
    re.IGNORECASE,
)
KNOWN_CMP_SELECTORS = [
    "#onetrust-banner-sdk",
    "#onetrust-consent-sdk",
    ".onetrust-pc-dark-filter",
    "#truste-consent-track",
    "#usercentrics-root",
    "#cmp-box-container",
    ".fc-consent-root",
    ".trustarc-background",
    "#overlay-page",
    ".CookieConsent",
    "#cookieConsent",
    "#cookie-banner",
    ".cookie-banner",
    "#cookie-notice",
    ".cookie-notice",
    "[id*='cookie'][id*='banner']",
    "[class*='cookie'][class*='banner']",
    "[id*='consent']",
    "[class*='consent']",
    "#sp-cc",
    ".sp-message-container",
]

POLICY_LINK_RE = re.compile(
    r"privacy\s*policy|privacy\s*notice|cookie\s*policy|data\s*policy|datenschutz",
    re.IGNORECASE,
)


def _dom_to_dict(element, depth=0):
    """Convert a Playwright ElementHandle subtree to a DOMNode-compatible dict."""
    if depth > 10:
        return None
    try:
        tag = element.evaluate("el => el.tagName.toLowerCase()") or "div"
        allowed = {"div","button","a","span","form","input","label","h1","h2","h3","p"}
        if tag not in allowed:
            return None

        el_id = element.evaluate("el => el.id || null")
        classes = element.evaluate(
            "el => Array.from(el.classList).slice(0,5)"
        ) or []
        text = element.evaluate(
            "el => el.innerText ? el.innerText.substring(0,80).toLowerCase() : ''"
        ) or ""
        attrs = {}
        if el_id:
            attrs["id"] = el_id
        if classes:
            attrs["class"] = " ".join(classes)
        if tag == "input":
            attrs["type"] = element.evaluate("el => el.type || 'text'")
            attrs["checked"] = str(element.evaluate("el => el.checked || false")).lower()

        safe_kws = ["accept","reject","decline","manage","options","save","confirm",
                    "necessary","marketing","analytics","custom","allow","update",
                    "choice","preferences","partners"]
        is_safe = any(k in text for k in safe_kws)
        is_interactive = tag in ("button","a","input") or element.evaluate(
            "el => el.getAttribute('role') === 'button'"
        )

        node = {
            "tag": tag,
            "id": el_id,
            "classes": classes,
            "attributes": attrs,
            "text_preview": text[:60] if (is_safe or is_interactive) else None,
            "children": [],
        }

        children = element.query_selector_all(":scope > *") or []
        for child in children[:20]:
            child_node = _dom_to_dict(child, depth + 1)
            if child_node:
                node["children"].append(child_node)

        if not node["children"] and not is_safe and not is_interactive and not el_id:
            return None
        return node
    except Exception:
        return None


def _find_banner(page):
    """Return (element, method) or (None, None). method = 'cmp'|'heuristic'."""
    for sel in KNOWN_CMP_SELECTORS:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                return el, "cmp"
        except Exception:
            pass

    # Heuristic: score all visible divs
    try:
        candidates = page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('div,section,aside').forEach(el => {
                    if (!el.offsetParent) return;
                    const h = el.offsetHeight, w = el.offsetWidth;
                    if (h < 30 || w < 100 || h > window.innerHeight * 0.95) return;
                    const text = (el.innerText || '').toLowerCase();
                    const id = (el.id || '').toLowerCase();
                    const cls = (typeof el.className === 'string' ? el.className : '').toLowerCase();
                    const style = window.getComputedStyle(el);
                    let score = 0;
                    if (text.includes('cookie') || text.includes('consent')) score += 10;
                    if (text.includes('accept') && text.includes('reject')) score += 20;
                    if (text.includes('manage') || text.includes('preferences')) score += 10;
                    if (id.includes('cookie') || id.includes('banner') || id.includes('consent')) score += 15;
                    if (cls.includes('cookie') || cls.includes('modal') || cls.includes('popup')) score += 10;
                    const z = parseInt(style.zIndex);
                    if (!isNaN(z) && z > 500) score += 15;
                    if (style.position === 'fixed' || style.position === 'sticky') score += 15;
                    if (score > 25) results.push({score, id: el.id, cls: el.className.substring(0,50)});
                });
                results.sort((a,b) => b.score - a.score);
                return results.slice(0,3);
            }
        """)
        if candidates:
            best = candidates[0]
            sel = None
            if best.get("id"):
                sel = f"#{best['id']}"
            elif best.get("cls"):
                first_cls = best["cls"].strip().split()[0]
                if first_cls:
                    sel = f".{first_cls}"
            if sel:
                el = page.query_selector(sel)
                if el and el.is_visible():
                    return el, "heuristic"
    except Exception:
        pass

    return None, None


def _find_policy_text(page, base_url):
    """Try to fetch the privacy policy text for the site."""
    try:
        links = page.query_selector_all("a")
        for link in links[:200]:
            try:
                text = link.inner_text() or ""
                href = link.get_attribute("href") or ""
                if POLICY_LINK_RE.search(text) and href:
                    if href.startswith("/"):
                        parsed = urlparse(base_url)
                        href = f"{parsed.scheme}://{parsed.netloc}{href}"
                    elif not href.startswith("http"):
                        continue
                    r = req_lib.get(href, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                    if r.ok:
                        # Strip HTML tags
                        clean = re.sub(r"<[^>]+>", " ", r.text)
                        clean = re.sub(r"\s+", " ", clean).strip()
                        return clean[:50000], href
            except Exception:
                pass
    except Exception:
        pass
    return None, None


def _call_synthesize(dom_dict, url):
    try:
        payload = {
            "url": urlparse(url).netloc,
            "dom_structure": dom_dict,
            "user_preferences": DEFAULT_PREFS,
        }
        t0 = time.time()
        resp = req_lib.post(f"{BACKEND}/synthesize", json=payload, timeout=180)
        latency = (time.time() - t0) * 1000
        if resp.ok:
            return resp.json(), latency
    except Exception as e:
        print(f"    synthesize error: {e}")
    return None, 0.0


def _call_analyze_policy(text, url):
    try:
        payload = {"url": url, "text": text}
        t0 = time.time()
        resp = req_lib.post(f"{BACKEND}/analyze_policy", json=payload, timeout=180)
        latency = (time.time() - t0) * 1000
        if resp.ok:
            return resp.json(), latency
    except Exception as e:
        print(f"    policy error: {e}")
    return None, 0.0


def run_benchmark():
    print(f"\n{'='*60}")
    print(f"PrivacyLens Benchmark  |  {len(SITES)} sites  |  {datetime.now(timezone.utc).isoformat()}")
    print(f"{'='*60}\n")

    # Verify backend is up
    try:
        resp = req_lib.get(f"{BACKEND}/", timeout=5)
        print(f"Backend: {resp.json()}\n")
    except Exception:
        print("ERROR: Backend not reachable at http://127.0.0.1:8000")
        print("Start it with: cd backend && python main.py")
        sys.exit(1)

    results = []
    csv_rows = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        for i, site in enumerate(SITES, 1):
            url = site["url"]
            category = site["category"]
            domain = urlparse(url).netloc
            print(f"[{i:02d}/{len(SITES)}] {domain}  ({category})")
            # Fresh page per site to prevent cross-site navigation bleed
            page = context.new_page()
            page.set_default_timeout(20000)

            rec = {
                "domain": domain,
                "url": url,
                "category": category,
                "banner_detected": False,
                "detection_method": "none",
                "outcome": "NO_BANNER",
                "confidence": 0.0,
                "action_count": 0,
                "empty_selectors": 0,
                "synthesize_latency_ms": 0.0,
                "policy_risk_level": "N/A",
                "policy_score": None,
                "policy_latency_ms": 0.0,
                "error": "",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                time.sleep(2.5)  # let dynamic banners render

                banner_el, method = _find_banner(page)

                if banner_el:
                    rec["banner_detected"] = True
                    rec["detection_method"] = method
                    print(f"    Banner found ({method})")

                    dom_dict = _dom_to_dict(banner_el)
                    if dom_dict:
                        rule, latency = _call_synthesize(dom_dict, url)
                        if rule:
                            actions = rule.get("actions", [])
                            empty_sel = sum(
                                1 for a in actions if not (a.get("selector") or "").strip()
                            )
                            rec["outcome"] = rule.get("outcome", "UNKNOWN")
                            rec["confidence"] = rule.get("confidence", 0.0)
                            rec["action_count"] = len(actions)
                            rec["empty_selectors"] = empty_sel
                            rec["synthesize_latency_ms"] = round(latency, 1)
                            print(f"    Rule: {rec['outcome']}  conf={rec['confidence']:.2f}  "
                                  f"actions={len(actions)}  latency={latency:.0f}ms")
                        else:
                            rec["outcome"] = "API_ERROR"
                    else:
                        rec["outcome"] = "DOM_PARSE_FAILED"
                else:
                    print("    No banner detected")

                # Privacy policy analysis
                policy_text, policy_url = _find_policy_text(page, url)
                if policy_text:
                    analysis, p_latency = _call_analyze_policy(policy_text, policy_url or url)
                    if analysis:
                        rec["policy_risk_level"] = analysis.get("risk_level", "N/A")
                        rec["policy_score"] = analysis.get("score")
                        rec["policy_latency_ms"] = round(p_latency, 1)
                        print(f"    Policy: {rec['policy_risk_level']}  score={rec['policy_score']}  "
                              f"latency={p_latency:.0f}ms")

            except PWTimeout:
                rec["error"] = "page_timeout"
                print(f"    TIMEOUT")
            except Exception as e:
                rec["error"] = str(e)[:120]
                print(f"    ERROR: {rec['error']}")
            finally:
                try:
                    page.close()
                except Exception:
                    pass

            results.append(rec)
            csv_rows.append(rec)
            print()

        context.close()
        browser.close()

    # Write JSON
    out_json = os.path.join(RESULTS_DIR, "results.json")
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to {out_json}")

    # Write CSV
    out_csv = os.path.join(RESULTS_DIR, "results.csv")
    if csv_rows:
        with open(out_csv, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
            writer.writeheader()
            writer.writerows(csv_rows)
    print(f"CSV saved to {out_csv}")

    # Quick summary
    total = len(results)
    detected = sum(1 for r in results if r["banner_detected"])
    action_success = sum(1 for r in results if r["outcome"] in ("CUSTOMIZED","REJECT_ALL","OPEN_OPTIONS"))
    errors = sum(1 for r in results if r["error"])
    print(f"\nSummary: {detected}/{total} banners detected  |  "
          f"{action_success}/{total} rules generated  |  {errors} errors")

    return results


if __name__ == "__main__":
    run_benchmark()
