"""Interactive HTML dashboard, detail pages, history trends, and Shields.io badge generator."""

from __future__ import annotations

import datetime
import html as html_lib
import json
import os
import re
from typing import Any, Dict, List, Optional

from resp_compat.version import (
    REDIS_REPORT_VERSIONS,
    VALKEY_REPORT_VERSIONS,
    format_short_version,
)

MAX_HISTORY_DAYS = 90


def _safe_slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "unknown"


def load_result_files(input_dir: str) -> List[Dict[str, Any]]:
    """Load all *.json SuiteRunReport files from a directory (recursively)."""
    reports: List[Dict[str, Any]] = []
    for root, _, files in os.walk(input_dir):
        for fname in sorted(files):
            if not fname.endswith(".json"):
                continue
            if fname in ("data.json", "history.json"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and "product" in data and "summary" in data:
                    reports.append(data)
            except Exception as exc:
                print(f"[report] Skipping invalid JSON {fpath}: {exc}")

    # Deduplicate by product name keeping the newest timestamp
    dedup: Dict[str, Dict[str, Any]] = {}
    for rep in reports:
        key = rep["product"]
        prev = dedup.get(key)
        if prev is None or rep.get("timestamp_utc", "") >= prev.get("timestamp_utc", ""):
            dedup[key] = rep

    # Sort: opensource first, then cloud providers; within each, standalone before cluster
    provider_order = {
        "opensource": 0,
        "aliyun": 1,
        "aws": 2,
        "azure": 3,
        "gcp": 4,
        "tencent": 5,
        "huawei": 6,
    }

    def sort_key(r: Dict[str, Any]):
        p_ord = provider_order.get(r.get("provider", "custom"), 9)
        m_ord = 0 if r.get("mode", "standalone") == "standalone" else 1
        # Keep Valkey first as the primary baseline, followed by Redis, then others
        name = r.get("product", "")
        top_ord = 0 if name.startswith("Valkey") else (1 if name.startswith("Redis") else 2)
        return (m_ord, p_ord, top_ord, name.lower())

    return sorted(dedup.values(), key=sort_key)


def update_history(
    reports: List[Dict[str, Any]],
    existing_history_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Append today's snapshot to rolling daily history."""
    history: Dict[str, Any] = {"entries": []}
    if existing_history_path and os.path.exists(existing_history_path):
        try:
            with open(existing_history_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict) and isinstance(loaded.get("entries"), list):
                history = loaded
        except Exception:
            pass

    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    snapshot: Dict[str, Any] = {
        "date": today,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "products": {},
    }

    for rep in reports:
        prod = rep["product"]
        s = rep.get("summary", {})
        r_map = s.get("redis", {})
        v_map = s.get("valkey", {})
        snapshot["products"][prod] = {
            "provider": rep.get("provider", "opensource"),
            "mode": rep.get("mode", "standalone"),
            "version": rep.get("detected_version") or rep.get("configured_version"),
            "redis_7_2": r_map.get("7.2.0", {}).get("rate"),
            "redis_8_0": r_map.get("8.0.0", {}).get("rate"),
            "redis_8_12": r_map.get("8.12.0", {}).get("rate"),
            "valkey_8_1": v_map.get("8.1.0", {}).get("rate"),
            "valkey_9_2": v_map.get("9.2.0", {}).get("rate"),
            "overall": s.get("overall", {}).get("rate"),
        }

    entries = [e for e in history["entries"] if e.get("date") != today]
    entries.append(snapshot)
    entries.sort(key=lambda e: e.get("date", ""))
    history["entries"] = entries[-MAX_HISTORY_DAYS:]
    return history


def _badge_color(rate: float) -> str:
    if rate >= 100.0:
        return "brightgreen"
    if rate >= 95.0:
        return "green"
    if rate >= 80.0:
        return "orange"
    return "red"


def _write_badges(output_dir: str, reports: List[Dict[str, Any]]) -> None:
    badge_dir = os.path.join(output_dir, "badges")
    os.makedirs(badge_dir, exist_ok=True)
    for rep in reports:
        slug = _safe_slug(rep["product"])
        r72 = rep.get("summary", {}).get("redis", {}).get("7.2.0", {}).get("rate", 0.0)
        r812 = rep.get("summary", {}).get("redis", {}).get("8.12.0", {}).get("rate", 0.0)
        v92 = rep.get("summary", {}).get("valkey", {}).get("9.2.0", {}).get("rate", 0.0)

        payload = {
            "schemaVersion": 1,
            "label": f"RESP ({rep['product']})",
            "message": f"R7.2 {r72:.1f}% | R8.12 {r812:.1f}% | V9.2 {v92:.1f}%",
            "color": _badge_color(r72),
        }
        with open(os.path.join(badge_dir, f"{slug}.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)


def _write_detail_page(output_dir: str, rep: Dict[str, Any]) -> str:
    details_dir = os.path.join(output_dir, "details")
    os.makedirs(details_dir, exist_ok=True)
    slug = _safe_slug(rep["product"])
    rel_path = f"details/{slug}.html"
    full_path = os.path.join(output_dir, rel_path)

    version_str = rep.get("detected_version") or rep.get("configured_version") or "unknown"
    cases = rep.get("cases", [])
    executed = [c for c in cases if c.get("status") != "skipped"]
    failed = [c for c in executed if c.get("status") == "failed"]
    passed = [c for c in executed if c.get("status") == "passed"]

    rows_html: List[str] = []
    # Put failed tests first for immediate visibility
    for c in failed + passed:
        st = c["status"]
        badge_cls = "pass" if st == "passed" else "fail"
        cmd_preview = html_lib.escape(" ; ".join(c.get("commands", [])))
        reason_html = html_lib.escape(str(c.get("reason") or ""))
        failed_cmd = html_lib.escape(str(c.get("failed_command") or ""))
        v_since = html_lib.escape(str(c.get("valkey_since") or (c.get("since") if c.get("spec") != "redis" else "—")))
        r_since = html_lib.escape(str(c.get("since") if c.get("spec") != "valkey" else "—"))
        rows_html.append(
            f'<tr class="row-{badge_cls}" data-status="{badge_cls}" data-cat="{html_lib.escape(c.get("category", "other"))}">'
            f'<td><span class="pill {badge_cls}">{st.upper()}</span></td>'
            f'<td><code>{html_lib.escape(c["name"])}</code></td>'
            f'<td>{html_lib.escape(c.get("category", "other"))}</td>'
            f'<td>{r_since}</td>'
            f'<td>{v_since}</td>'
            f'<td>RESP{c.get("protocol", 2)}</td>'
            f'<td>{c.get("duration_ms", 0):.1f} ms</td>'
            f'<td class="detail-cell">'
            + (f'<div class="err-box"><strong>Cmd:</strong> <code>{failed_cmd}</code><br><strong>Reason:</strong> {reason_html}</div>' if st == "failed" else f'<details><summary>Commands ({len(c.get("commands", []))})</summary><code>{cmd_preview}</code></details>')
            + '</td></tr>'
        )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_lib.escape(rep.get('display_name', rep['product']))} — RESP Compatibility Details</title>
<style>
  :root {{ --bg:#f5f7fb; --card:#ffffff; --border:#dce3ee; --text:#0f172a; --muted:#64748b; --pass:#15803d; --fail:#b91c1c; --accent:#0284c7; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
  .wrap {{ max-width:1400px; margin:0 auto; padding:24px; }}
  a {{ color:var(--accent); text-decoration:none; }}
  .top {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:20px; padding-bottom:16px; border-bottom:1px solid var(--border); }}
  .meta {{ color:var(--muted); font-size:14px; }}
  .controls {{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:16px; }}
  input, select, button {{ background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:8px 12px; font-size:14px; cursor:pointer; }}
  button.active {{ border-color:var(--accent); background:rgba(2,132,199,.12); color:var(--accent); font-weight:600; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--border); border-radius:8px; overflow:hidden; font-size:13px; }}
  th, td {{ padding:9px 12px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }}
  th {{ background:#f1f5f9; color:var(--muted); font-weight:600; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }}
  .pill.pass {{ background:#dcfce7; color:#15803d; border:1px solid #86efac; }}
  .pill.fail {{ background:#fee2e2; color:#b91c1c; border:1px solid #fca5a5; }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12px; word-break:break-word; }}
  .err-box {{ background:#fef2f2; border:1px solid #fecaca; color:#991b1b; padding:8px; border-radius:6px; font-size:12px; }}
  .detail-cell {{ max-width:460px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <div><a href="../index.html">&larr; Back to Compatibility Matrix</a></div>
      <h1 style="margin:6px 0 4px">{html_lib.escape(rep.get('display_name', rep['product']))} <span style="font-size:16px;color:var(--muted)">({html_lib.escape(str(version_str))})</span></h1>
      <div class="meta">Provider: <strong>{html_lib.escape(rep.get('provider', 'opensource'))}</strong> &middot; Mode: <strong>{html_lib.escape(rep.get('mode', 'standalone'))}</strong> &middot; Executed: <strong>{len(executed)}</strong> &middot; Passed: <strong style="color:#15803d">{len(passed)}</strong> &middot; Failed: <strong style="color:#b91c1c">{len(failed)}</strong> &middot; Tested: {html_lib.escape(rep.get('timestamp_utc', ''))}</div>
    </div>
  </div>
  <div class="controls">
    <input id="q" type="search" placeholder="Filter by test name or command..." style="min-width:280px">
    <button class="fbtn active" data-f="all">All ({len(executed)})</button>
    <button class="fbtn" data-f="fail">Failed ({len(failed)})</button>
    <button class="fbtn" data-f="pass">Passed ({len(passed)})</button>
  </div>
  <table>
    <thead>
      <tr><th>Status</th><th>Test Case</th><th>Category</th><th>Redis Since</th><th>Valkey Since</th><th>Proto</th><th>Time</th><th>Details</th></tr>
    </thead>
    <tbody id="tb">{''.join(rows_html)}</tbody>
  </table>
</div>
<script>
const rows = Array.from(document.querySelectorAll('#tb tr'));
let statusFilter = 'all';
function apply() {{
  const q = document.getElementById('q').value.trim().toLowerCase();
  for (const r of rows) {{
    const okStatus = statusFilter === 'all' || r.dataset.status === statusFilter;
    const okQ = !q || r.textContent.toLowerCase().includes(q);
    r.style.display = (okStatus && okQ) ? '' : 'none';
  }}
}}
document.getElementById('q').addEventListener('input', apply);
document.querySelectorAll('.fbtn').forEach(b => b.addEventListener('click', () => {{
  document.querySelectorAll('.fbtn').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  statusFilter = b.dataset.f;
  apply();
}}));
</script>
</body>
</html>
"""
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(page)
    return rel_path


def generate_dashboard(
    reports: List[Dict[str, Any]],
    output_dir: str,
    *,
    existing_history_path: Optional[str] = None,
    redis_versions: Optional[List[str]] = None,
    valkey_versions: Optional[List[str]] = None,
) -> str:
    """Generate the full GitHub Pages site: index.html, details/*.html, data.json, history.json, badges/*.json."""
    os.makedirs(output_dir, exist_ok=True)
    r_versions = redis_versions or REDIS_REPORT_VERSIONS
    v_versions = valkey_versions or VALKEY_REPORT_VERSIONS

    # Write static detail pages & badges
    detail_links: Dict[str, str] = {}
    for rep in reports:
        detail_links[rep["product"]] = _write_detail_page(output_dir, rep)
    _write_badges(output_dir, reports)

    # Update rolling history
    history = update_history(reports, existing_history_path=existing_history_path)
    with open(os.path.join(output_dir, "history.json"), "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    generated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Compact payload embedded in index.html + saved as data.json
    # Store full case results cleanly so interactive modal & diff comparator work instantaneously
    dashboard_data = {
        "generated_utc": generated_utc,
        "redis_versions": r_versions,
        "valkey_versions": v_versions,
        "reports": [
            {
                "product": rep["product"],
                "display_name": rep.get("display_name", rep["product"]),
                "provider": rep.get("provider", "opensource"),
                "mode": rep.get("mode", "standalone"),
                "configured_version": rep.get("configured_version", "latest"),
                "detected_version": rep.get("detected_version"),
                "timestamp_utc": rep.get("timestamp_utc"),
                "duration_sec": rep.get("duration_sec", 0),
                "detail_url": detail_links[rep["product"]],
                "summary": rep.get("summary", {}),
                "cases": [
                    {
                        "n": c["name"],
                        "c": c.get("category", "other"),
                        "s": c.get("since", "1.0.0"),
                        "sp": c.get("spec", "both"),
                        "vs": c.get("valkey_since"),
                        "p": c.get("protocol", 2),
                        "st": c["status"],
                        "r": c.get("reason"),
                        "fc": c.get("failed_command"),
                        "ms": c.get("duration_ms", 0),
                    }
                    for c in rep.get("cases", [])
                    if c.get("status") != "skipped"
                ],
            }
            for rep in reports
        ],
        "history": history.get("entries", []),
    }

    with open(os.path.join(output_dir, "data.json"), "w", encoding="utf-8") as f:
        json.dump(dashboard_data, f, separators=(",", ":"))

    # Safely escape </script> inside embedded JSON
    embedded_json = json.dumps(dashboard_data, separators=(",", ":")).replace("</", "<\\/")

    index_html = _render_index_html(embedded_json, generated_utc)
    index_path = os.path.join(output_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_html)

    # Also write .nojekyll so GitHub Pages serves everything directly without Jekyll processing
    with open(os.path.join(output_dir, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    return index_path


def _render_index_html(embedded_json: str, generated_utc: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RESP Compatibility Matrix — Valkey &amp; Redis Ecosystem Benchmark</title>
<meta name="description" content="Automated daily RESP compatibility matrix benchmarked against Valkey (7.2–9.2) and Redis (4.0–8.12) across open-source and cloud-managed databases.">
<style>
  :root[data-theme="dark"] {{
    --bg: #0b0f17;
    --bg-elev: #111827;
    --card: #161f2e;
    --card-hover: #1c283b;
    --border: #263245;
    --text: #eef2f8;
    --muted: #8b9bb4;
    --accent: #38bdf8;
    --accent-soft: rgba(56, 189, 248, 0.14);
    --green-bg: rgba(16, 185, 129, 0.22);
    --green-fg: #34d399;
    --lime-bg: rgba(34, 197, 94, 0.14);
    --lime-fg: #86efac;
    --amber-bg: rgba(245, 158, 11, 0.18);
    --amber-fg: #fbbf24;
    --red-bg: rgba(239, 68, 68, 0.20);
    --red-fg: #f87171;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  }}
  :root[data-theme="light"] {{
    --bg: #f5f7fb;
    --bg-elev: #ffffff;
    --card: #ffffff;
    --card-hover: #f0f4fa;
    --border: #dce3ee;
    --text: #0f172a;
    --muted: #64748b;
    --accent: #0284c7;
    --accent-soft: rgba(2, 132, 199, 0.10);
    --green-bg: #dcfce7;
    --green-fg: #15803d;
    --lime-bg: #ecfccb;
    --lime-fg: #3f6212;
    --amber-bg: #fef3c7;
    --amber-fg: #b45309;
    --red-bg: #fee2e2;
    --red-fg: #b91c1c;
    --shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
  a {{ color:var(--accent); text-decoration:none; }}
  a:hover {{ text-decoration:underline; }}
  .container {{ max-width:1520px; margin:0 auto; padding:24px 20px 64px; }}
  header.hero {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-start; gap:16px; margin-bottom:24px; padding:24px; background:linear-gradient(135deg, var(--card) 0%, var(--bg-elev) 100%); border:1px solid var(--border); border-radius:16px; box-shadow:var(--shadow); }}
  .hero h1 {{ margin:0 0 6px; font-size:26px; letter-spacing:-0.02em; display:flex; align-items:center; gap:10px; }}
  .hero .badge-live {{ font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.06em; padding:3px 9px; border-radius:999px; background:var(--green-bg); color:var(--green-fg); border:1px solid var(--green-fg); }}
  .hero p {{ margin:0; color:var(--muted); font-size:14px; max-width:780px; }}
  .hero-actions {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
  .btn {{ display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:8px; border:1px solid var(--border); background:var(--card); color:var(--text); font-size:13px; font-weight:600; cursor:pointer; transition:all .15s; }}
  .btn:hover {{ background:var(--card-hover); text-decoration:none; border-color:var(--accent); }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:22px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px 18px; }}
  .kpi .label {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; }}
  .kpi .val {{ font-size:26px; font-weight:800; margin-top:4px; letter-spacing:-0.02em; }}
  .kpi .sub {{ font-size:12px; color:var(--muted); margin-top:2px; }}
  .toolbar {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:18px; }}
  .tabs {{ display:flex; gap:6px; flex-wrap:wrap; background:var(--card); padding:5px; border-radius:10px; border:1px solid var(--border); }}
  .tab {{ border:none; background:transparent; color:var(--muted); padding:8px 14px; border-radius:7px; font-size:13px; font-weight:600; cursor:pointer; transition:all .15s; }}
  .tab.active {{ background:var(--accent-soft); color:var(--accent); }}
  .filters {{ display:flex; gap:8px; flex-wrap:wrap; align-items:center; }}
  .filters input, .filters select {{ background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 12px; font-size:13px; }}
  .section-title {{ display:flex; align-items:center; justify-content:space-between; margin:22px 0 10px; }}
  .section-title h2 {{ margin:0; font-size:17px; display:flex; align-items:center; gap:8px; }}
  .table-wrap {{ overflow-x:auto; background:var(--card); border:1px solid var(--border); border-radius:12px; box-shadow:var(--shadow); }}
  table.matrix {{ width:100%; border-collapse:collapse; font-size:13px; }}
  table.matrix th, table.matrix td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:center; white-space:nowrap; }}
  table.matrix th {{ background:var(--bg-elev); color:var(--muted); font-weight:700; font-size:12px; position:sticky; top:0; z-index:2; }}
  table.matrix th:first-child, table.matrix td:first-child {{ text-align:left; position:sticky; left:0; background:var(--card); z-index:1; border-right:1px solid var(--border); min-width:240px; }}
  table.matrix th:first-child {{ background:var(--bg-elev); z-index:3; }}
  table.matrix tbody tr:hover td {{ background:var(--card-hover); }}
  .prod-cell {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
  .prod-name {{ font-weight:700; color:var(--text); }}
  .prod-ver {{ font-size:11px; color:var(--muted); font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }}
  .tag-prov {{ font-size:10px; font-weight:700; text-transform:uppercase; padding:2px 6px; border-radius:5px; border:1px solid var(--border); color:var(--muted); }}
  .tag-prov.cloud {{ color:#c084fc; border-color:rgba(192,132,252,.4); background:rgba(192,132,252,.1); }}
  .tag-prov.oss {{ color:#38bdf8; border-color:rgba(56,189,248,.35); background:rgba(56,189,248,.08); }}
  .cell-btn {{ display:inline-block; min-width:64px; padding:5px 8px; border-radius:7px; font-weight:700; font-size:12px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; border:1px solid transparent; cursor:pointer; transition:transform .1s; }}
  .cell-btn:hover {{ transform:scale(1.06); border-color:var(--accent); }}
  .c-100 {{ background:var(--green-bg); color:var(--green-fg); }}
  .c-95 {{ background:var(--lime-bg); color:var(--lime-fg); }}
  .c-80 {{ background:var(--amber-bg); color:var(--amber-fg); }}
  .c-low {{ background:var(--red-bg); color:var(--red-fg); }}
  .c-na {{ color:var(--muted); font-size:12px; }}
  .panel {{ display:none; }}
  .panel.active {{ display:block; }}
  .diff-controls {{ display:flex; gap:12px; flex-wrap:wrap; align-items:center; margin-bottom:16px; background:var(--card); padding:14px; border-radius:12px; border:1px solid var(--border); }}
  .diff-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:14px; }}
  .diff-card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; max-height:540px; overflow:auto; }}
  .diff-card h3 {{ margin:0 0 10px; font-size:15px; }}
  .diff-item {{ padding:6px 8px; border-bottom:1px solid var(--border); font-size:12px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }}
  .chart-card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px; }}
  .modal-backdrop {{ display:none; position:fixed; inset:0; background:rgba(0,0,0,.65); z-index:100; align-items:center; justify-content:center; padding:20px; }}
  .modal-backdrop.open {{ display:flex; }}
  .modal {{ background:var(--bg-elev); border:1px solid var(--border); border-radius:14px; width:100%; max-width:1040px; max-height:86vh; display:flex; flex-direction:column; box-shadow:var(--shadow); }}
  .modal-head {{ padding:16px 20px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; gap:12px; }}
  .modal-body {{ padding:16px 20px; overflow:auto; flex:1; }}
  .case-row {{ padding:10px 12px; border:1px solid var(--border); border-radius:8px; margin-bottom:8px; background:var(--card); }}
  .case-row.failed {{ border-left:4px solid var(--red-fg); }}
  .case-row.passed {{ border-left:4px solid var(--green-fg); }}
  .case-top {{ display:flex; justify-content:space-between; gap:10px; flex-wrap:wrap; font-size:13px; }}
  .case-err {{ margin-top:6px; font-size:12px; color:var(--red-fg); font-family:ui-monospace,SFMono-Regular,Menlo,monospace; word-break:break-word; }}
  footer {{ margin-top:40px; padding-top:18px; border-top:1px solid var(--border); color:var(--muted); font-size:13px; display:flex; flex-wrap:wrap; justify-content:space-between; gap:10px; }}
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div>
      <h1>RESP Compatibility Matrix <span class="badge-live">Daily Automated</span></h1>
      <p>Continuous, automated RESP2 &amp; RESP3 compatibility benchmark with <strong>Valkey (7.2 &ndash; 9.2)</strong> as the primary baseline alongside <strong>Redis (4.0 &ndash; 8.12)</strong>, covering open-source engines (Valkey, Redis, Dragonfly, Garnet, Kvrocks, KeyDB, Pika, Redict) and managed cloud services (Alibaba Cloud, AWS, Azure, GCP, Tencent, Huawei) in both Standalone and Cluster modes.</p>
    </div>
    <div class="hero-actions">
      <button class="btn" id="themeBtn" title="Toggle light/dark theme">Dark Mode</button>
      <a class="btn" href="data.json" target="_blank">JSON API</a>
      <a class="btn" href="https://github.com/tair-opensource/resp-compatibility" target="_blank">GitHub Repo</a>
    </div>
  </header>

  <section class="kpis" id="kpis"></section>

  <div class="toolbar">
    <div class="tabs" id="tabs">
      <button class="tab active" data-tab="valkey">Valkey Spec (7.2 &ndash; 9.2)</button>
      <button class="tab" data-tab="redis">Redis Spec (4.0 &ndash; 8.12)</button>
      <button class="tab" data-tab="categories">By Category</button>
      <button class="tab" data-tab="diff">Compare Products</button>
      <button class="tab" data-tab="trends">Daily Trends</button>
    </div>
    <div class="filters">
      <input id="searchProd" type="search" placeholder="Filter database...">
      <select id="modeFilter">
        <option value="all">Standalone + Cluster</option>
        <option value="standalone">Standalone Only</option>
        <option value="cluster">Cluster Only</option>
      </select>
      <select id="providerFilter">
        <option value="all">All Providers</option>
        <option value="opensource">Open-Source Only</option>
        <option value="cloud">Cloud Managed Only</option>
      </select>
    </div>
  </div>

  <div class="panel active" id="panel-valkey"></div>
  <div class="panel" id="panel-redis"></div>
  <div class="panel" id="panel-categories"></div>
  <div class="panel" id="panel-diff"></div>
  <div class="panel" id="panel-trends"></div>

  <footer>
    <div>Generated automatically by <a href="https://github.com/tair-opensource/resp-compatibility">tair-opensource/resp-compatibility</a> on <strong>{generated_utc}</strong>.</div>
    <div>Legend: <span class="c-100" style="padding:2px 6px;border-radius:4px">100%</span> <span class="c-95" style="padding:2px 6px;border-radius:4px">95–99.9%</span> <span class="c-80" style="padding:2px 6px;border-radius:4px">80–94.9%</span> <span class="c-low" style="padding:2px 6px;border-radius:4px">&lt;80%</span> &middot; Click any score cell for case-level diagnostics.</div>
  </footer>
</div>

<div class="modal-backdrop" id="modalBg">
  <div class="modal">
    <div class="modal-head">
      <div>
        <strong id="modalTitle" style="font-size:16px"></strong>
        <div id="modalSub" style="font-size:12px;color:var(--muted)"></div>
      </div>
      <div style="display:flex;gap:8px;align-items:center">
        <a id="modalFullLink" class="btn" href="#" target="_blank">Full Report Page</a>
        <button class="btn" id="modalClose">&times; Close</button>
      </div>
    </div>
    <div class="modal-body">
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">
        <input id="modalSearch" type="search" placeholder="Search test case..." style="background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:7px;padding:6px 10px;min-width:220px">
        <button class="btn" id="mFilterFail">Failed Only</button>
        <button class="btn" id="mFilterAll">All Cases</button>
      </div>
      <div id="modalList"></div>
    </div>
  </div>
</div>

<script id="resp-data" type="application/json">{embedded_json}</script>
<script>
const DATA = JSON.parse(document.getElementById('resp-data').textContent);
const REPORTS = DATA.reports || [];

function parseVer(v) {{
  const m = String(v || '0.0.0').match(/(\d+)(?:\.(\d+))?(?:\.(\d+))?/);
  return m ? [parseInt(m[1]||0,10), parseInt(m[2]||0,10), parseInt(m[3]||0,10)] : [0,0,0];
}}
function verLe(a, b) {{
  const pa = parseVer(a), pb = parseVer(b);
  for (let i=0;i<3;i++) {{ if (pa[i] !== pb[i]) return pa[i] < pb[i]; }}
  return true;
}}
function shortVer(v) {{
  const p = parseVer(v);
  return p[2] === 0 ? `${{p[0]}}.${{p[1]}}` : `${{p[0]}}.${{p[1]}}.${{p[2]}}`;
}}
function rateClass(rate) {{
  if (rate >= 100) return 'c-100';
  if (rate >= 95) return 'c-95';
  if (rate >= 80) return 'c-80';
  return 'c-low';
}}
function esc(s) {{
  return String(s ?? '').replace(/[&<>"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m]));
}}

function filteredReports() {{
  const q = document.getElementById('searchProd').value.trim().toLowerCase();
  const mf = document.getElementById('modeFilter').value;
  const pf = document.getElementById('providerFilter').value;
  return REPORTS.filter(r => {{
    if (mf !== 'all' && r.mode !== mf) return false;
    if (pf === 'opensource' && r.provider !== 'opensource') return false;
    if (pf === 'cloud' && r.provider === 'opensource') return false;
    if (q && !(`${{r.product}} ${{r.display_name}} ${{r.provider}} ${{r.detected_version||''}}`).toLowerCase().includes(q)) return false;
    return true;
  }});
}}

function renderKPIs() {{
  const oss = REPORTS.filter(r => r.provider === 'opensource').length;
  const cloud = REPORTS.length - oss;
  const standaloneCnt = REPORTS.filter(r => r.mode === 'standalone').length;
  const clusterCnt = REPORTS.filter(r => r.mode === 'cluster').length;
  const maxCases = REPORTS.reduce((m, r) => Math.max(m, (r.cases||[]).length), 0);
  const valkey92Pass = REPORTS.filter(r => (r.summary?.valkey?.['9.2.0']?.rate || 0) >= 100).length;
  document.getElementById('kpis').innerHTML = `
    <div class="kpi"><div class="label">Databases Tested</div><div class="val">${{REPORTS.length}}</div><div class="sub">${{standaloneCnt}} Standalone &middot; ${{clusterCnt}} Cluster (${{oss}} OSS, ${{cloud}} Cloud)</div></div>
    <div class="kpi"><div class="label">Primary Baseline</div><div class="val">Valkey 9.2</div><div class="sub">Valkey 7.2&ndash;9.2 &middot; Redis 4.0&ndash;8.12</div></div>
    <div class="kpi"><div class="label">Active CTS Cases</div><div class="val">${{maxCases}}</div><div class="sub">RESP2 + RESP3 &middot; Dual-mode</div></div>
    <div class="kpi"><div class="label">100% Valkey 9.2</div><div class="val">${{valkey92Pass}}</div><div class="sub">Engines passing all Valkey 9.2 tests</div></div>
  `;
}}

function renderSpecMatrix(spec, containerId) {{
  const versions = spec === 'redis' ? DATA.redis_versions : DATA.valkey_versions;
  const list = filteredReports();
  const standalone = list.filter(r => r.mode === 'standalone');
  const cluster = list.filter(r => r.mode === 'cluster');

  function makeTable(title, items) {{
    if (!items.length) return '';
    const ths = versions.map(v => `<th>${{shortVer(v)}}</th>`).join('');
    const rows = items.map(r => {{
      const verLabel = r.detected_version || r.configured_version || 'latest';
      const provCls = r.provider === 'opensource' ? 'oss' : 'cloud';
      const specMap = (r.summary && r.summary[spec]) || {{}};
      const tds = versions.map(v => {{
        const s = specMap[v];
        if (!s || !s.total) return `<td><span class="c-na">&mdash;</span></td>`;
        const cls = rateClass(s.rate);
        return `<td><button class="cell-btn ${{cls}}" title="${{s.passed}}/${{s.total}} passed (${{s.failed}} failed)" onclick="openCellModal('${{esc(r.product)}}','${{spec}}','${{v}}')">${{s.rate.toFixed(1)}}%</button></td>`;
      }}).join('');
      const isBaseline = r.product === 'Valkey' || r.product === 'ValkeyCluster';
      const baseTag = isBaseline ? `<span class="tag-prov" style="color:var(--green-fg);border-color:var(--green-fg);background:var(--green-bg);margin-left:6px">BASELINE</span>` : '';
      return `<tr>
        <td>
          <div class="prod-cell">
            <div>
              <div class="prod-name"><a href="${{esc(r.detail_url)}}">${{esc(r.display_name)}}</a>${{baseTag}}</div>
              <div class="prod-ver">${{esc(verLabel)}} &middot; ${{r.duration_sec}}s</div>
            </div>
            <span class="tag-prov ${{provCls}}">${{esc(r.provider)}}</span>
          </div>
        </td>
        ${{tds}}
      </tr>`;
    }}).join('');
    return `
      <div class="section-title"><h2>${{title}} <span style="font-size:12px;color:var(--muted);font-weight:500">(${{items.length}} databases)</span></h2></div>
      <div class="table-wrap"><table class="matrix"><thead><tr><th>Database / Detected Version</th>${{ths}}</tr></thead><tbody>${{rows}}</tbody></table></div>
    `;
  }}

  const html = makeTable('Standalone Databases', standalone) + makeTable('Cluster Databases', cluster);
  document.getElementById(containerId).innerHTML = html || '<p style="color:var(--muted)">No matching databases found.</p>';
}}

function renderCategoryMatrix() {{
  const list = filteredReports();
  const catSet = new Set();
  list.forEach(r => Object.keys(r.summary?.categories || {{}}).forEach(c => catSet.add(c)));
  const cats = Array.from(catSet).sort();
  if (!list.length || !cats.length) {{
    document.getElementById('panel-categories').innerHTML = '<p style="color:var(--muted)">No category data available.</p>';
    return;
  }}
  const ths = cats.map(c => `<th>${{esc(c.replace('_',' '))}}</th>`).join('');
  const rows = list.map(r => {{
    const cmap = r.summary?.categories || {{}};
    const tds = cats.map(c => {{
      const s = cmap[c];
      if (!s || !s.total) return `<td><span class="c-na">&mdash;</span></td>`;
      return `<td><button class="cell-btn ${{rateClass(s.rate)}}" title="${{s.passed}}/${{s.total}} passed" onclick="openCatModal('${{esc(r.product)}}','${{esc(c)}}')">${{s.rate.toFixed(0)}}%</button></td>`;
    }}).join('');
    return `<tr><td><div class="prod-cell"><div><div class="prod-name">${{esc(r.display_name)}}</div><div class="prod-ver">${{esc(r.mode)}} &middot; ${{esc(r.detected_version || r.configured_version)}}</div></div></div></td>${{tds}}</tr>`;
  }}).join('');
  document.getElementById('panel-categories').innerHTML = `
    <div class="section-title"><h2>Compatibility by Command Category</h2></div>
    <div class="table-wrap"><table class="matrix"><thead><tr><th>Database</th>${{ths}}</tr></thead><tbody>${{rows}}</tbody></table></div>
  `;
}}

function renderDiffPanel() {{
  const panel = document.getElementById('panel-diff');
  if (REPORTS.length < 2) {{
    panel.innerHTML = '<p style="color:var(--muted)">Need at least 2 tested databases to compare.</p>';
    return;
  }}
  const opts = REPORTS.map(r => `<option value="${{esc(r.product)}}">${{esc(r.display_name)}} (${{esc(r.mode)}} &middot; ${{esc(r.detected_version||r.configured_version)}})</option>`).join('');
  panel.innerHTML = `
    <div class="diff-controls">
      <label>Database A: <select id="diffA">${{opts}}</select></label>
      <label>Database B: <select id="diffB">${{opts}}</select></label>
    </div>
    <div id="diffOut"></div>
  `;
  const selA = document.getElementById('diffA');
  const selB = document.getElementById('diffB');
  selB.selectedIndex = Math.min(1, REPORTS.length - 1);
  function computeDiff() {{
    const rA = REPORTS.find(r => r.product === selA.value);
    const rB = REPORTS.find(r => r.product === selB.value);
    const mapA = new Map((rA.cases||[]).map(c => [c.n, c]));
    const mapB = new Map((rB.cases||[]).map(c => [c.n, c]));
    const allNames = Array.from(new Set([...mapA.keys(), ...mapB.keys()])).sort();
    const onlyA = [], onlyB = [], bothFail = [];
    let bothPass = 0;
    for (const n of allNames) {{
      const a = mapA.get(n), b = mapB.get(n);
      if (!a || !b) continue;
      if (a.st === 'passed' && b.st === 'passed') bothPass++;
      else if (a.st === 'passed' && b.st === 'failed') onlyA.push({{n, c: a.c, reason: b.r}});
      else if (a.st === 'failed' && b.st === 'passed') onlyB.push({{n, c: b.c, reason: a.r}});
      else bothFail.push({{n, c: a.c}});
    }}
    const renderItems = arr => arr.length ? arr.map(x => `<div class="diff-item"><strong>${{esc(x.n)}}</strong> <span style="color:var(--muted)">[${{esc(x.c)}}]</span>${{x.reason ? `<div style="color:var(--red-fg);margin-top:2px">${{esc(x.reason)}}</div>`:''}}</div>`).join('') : '<div style="color:var(--muted);font-size:13px">None</div>';
    document.getElementById('diffOut').innerHTML = `
      <div style="margin-bottom:12px;color:var(--muted);font-size:13px">Shared cases: <strong>${{bothPass + onlyA.length + onlyB.length + bothFail.length}}</strong> &middot; Both passed: <strong style="color:var(--green-fg)">${{bothPass}}</strong></div>
      <div class="diff-grid">
        <div class="diff-card"><h3 style="color:var(--green-fg)">Passed in ${{esc(rA.display_name)}}, Failed in ${{esc(rB.display_name)}} (${{onlyA.length}})</h3>${{renderItems(onlyA)}}</div>
        <div class="diff-card"><h3 style="color:var(--accent)">Passed in ${{esc(rB.display_name)}}, Failed in ${{esc(rA.display_name)}} (${{onlyB.length}})</h3>${{renderItems(onlyB)}}</div>
        <div class="diff-card"><h3 style="color:var(--red-fg)">Failed in Both (${{bothFail.length}})</h3>${{renderItems(bothFail)}}</div>
      </div>
    `;
  }}
  selA.addEventListener('change', computeDiff);
  selB.addEventListener('change', computeDiff);
  computeDiff();
}}

function renderTrendsPanel() {{
  const entries = DATA.history || [];
  const panel = document.getElementById('panel-trends');
  if (!entries.length) {{
    panel.innerHTML = '<div class="chart-card"><p style="color:var(--muted)">Historical trend data will accumulate automatically across daily CI runs.</p></div>';
    return;
  }}
  const prodNames = Array.from(new Set(entries.flatMap(e => Object.keys(e.products || {{}})))).sort();
  const colors = ['#38bdf8','#34d399','#fbbf24','#f87171','#c084fc','#fb923c','#2dd4bf','#a3e635','#f472b6','#60a5fa'];
  const W = 960, H = 300, P = 42;
  const xStep = entries.length > 1 ? (W - 2*P) / (entries.length - 1) : 0;
  const lines = prodNames.slice(0, 10).map((p, idx) => {{
    const pts = [];
    entries.forEach((e, i) => {{
      const v = e.products?.[p]?.valkey_9_2 ?? e.products?.[p]?.redis_7_2 ?? e.products?.[p]?.overall;
      if (typeof v === 'number') {{
        const x = P + (entries.length > 1 ? i * xStep : (W - 2*P)/2);
        const y = H - P - (Math.max(0, Math.min(100, v)) / 100) * (H - 2*P);
        pts.push(`${{x.toFixed(1)}},${{y.toFixed(1)}}`);
      }}
    }});
    if (!pts.length) return '';
    const col = colors[idx % colors.length];
    return pts.length === 1
      ? `<circle cx="${{pts[0].split(',')[0]}}" cy="${{pts[0].split(',')[1]}}" r="5" fill="${{col}}"><title>${{esc(p)}}</title></circle>`
      : `<polyline fill="none" stroke="${{col}}" stroke-width="2.2" points="${{pts.join(' ')}}" />`;
  }}).join('');
  const legend = prodNames.slice(0, 10).map((p, idx) => `<span style="display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:12px"><span style="width:10px;height:10px;border-radius:50%;background:${{colors[idx%colors.length]}};display:inline-block"></span>${{esc(p)}}</span>`).join('');
  panel.innerHTML = `
    <div class="chart-card">
      <h3 style="margin:0 0 8px;font-size:15px">Valkey 9.2 Compatibility Trend (${{entries.length}} daily snapshots)</h3>
      <div style="margin-bottom:10px">${{legend}}</div>
      <svg viewBox="0 0 ${{W}} ${{H}}" style="width:100%;max-height:320px;background:var(--bg-elev);border-radius:8px;border:1px solid var(--border)">
        <line x1="${{P}}" y1="${{P}}" x2="${{W-P}}" y2="${{P}}" stroke="var(--border)" stroke-dasharray="4"/>
        <line x1="${{P}}" y1="${{H/2}}" x2="${{W-P}}" y2="${{H/2}}" stroke="var(--border)" stroke-dasharray="4"/>
        <line x1="${{P}}" y1="${{H-P}}" x2="${{W-P}}" y2="${{H-P}}" stroke="var(--border)"/>
        <text x="6" y="${{P+4}}" fill="var(--muted)" font-size="11">100%</text>
        <text x="12" y="${{H/2+4}}" fill="var(--muted)" font-size="11">50%</text>
        <text x="18" y="${{H-P+4}}" fill="var(--muted)" font-size="11">0%</text>
        ${{lines}}
      </svg>
      <div style="margin-top:8px;font-size:12px;color:var(--muted)">Date range: ${{esc(entries[0].date)}} &rarr; ${{esc(entries[entries.length-1].date)}}</div>
    </div>
  `;
}}

let currentModalCases = [];
let modalFailedOnly = false;

function renderModalCases() {{
  const q = document.getElementById('modalSearch').value.trim().toLowerCase();
  const list = currentModalCases.filter(c => {{
    if (modalFailedOnly && c.st !== 'failed') return false;
    if (q && !(`${{c.n}} ${{c.c}} ${{c.r||''}} ${{c.fc||''}}`).toLowerCase().includes(q)) return false;
    return true;
  }});
  // Failed first
  list.sort((a,b) => (a.st === 'failed' ? 0 : 1) - (b.st === 'failed' ? 0 : 1) || a.n.localeCompare(b.n));
  document.getElementById('modalList').innerHTML = list.length ? list.map(c => `
    <div class="case-row ${{c.st}}">
      <div class="case-top">
        <div><strong>${{esc(c.n)}}</strong> <span style="color:var(--muted)">[${{esc(c.c)}} &middot; RESP${{c.p}} &middot; since ${{esc(c.s)}}]</span></div>
        <div style="font-weight:700;color:${{c.st==='passed'?'var(--green-fg)':'var(--red-fg)'}}">${{c.st.toUpperCase()}} (${{c.ms}}ms)</div>
      </div>
      ${{c.st==='failed' ? `<div class="case-err">${{c.fc ? `Cmd: ${{esc(c.fc)}} | ` : ''}}${{esc(c.r)}}</div>` : ''}}
    </div>
  `).join('') : '<p style="color:var(--muted)">No matching test cases.</p>';
}}

window.openCellModal = function(product, spec, version) {{
  const rep = REPORTS.find(r => r.product === product);
  if (!rep) return;
  currentModalCases = (rep.cases || []).filter(c => {{
    if (spec === 'redis') {{
      if (c.sp === 'valkey') return false;
      return verLe(c.s, version);
    }} else {{
      if (c.sp === 'redis' && !c.vs) return false;
      return verLe(c.vs || c.s, version);
    }}
  }});
  const failedCnt = currentModalCases.filter(c => c.st === 'failed').length;
  modalFailedOnly = failedCnt > 0;
  document.getElementById('modalTitle').textContent = `${{rep.display_name}} — ${{spec.toUpperCase()}} ${{shortVer(version)}}`;
  document.getElementById('modalSub').textContent = `${{currentModalCases.length - failedCnt}} / ${{currentModalCases.length}} passed (${{failedCnt}} failed) · Detected: ${{rep.detected_version || rep.configured_version}}`;
  document.getElementById('modalFullLink').href = rep.detail_url;
  document.getElementById('modalSearch').value = '';
  document.getElementById('modalBg').classList.add('open');
  renderModalCases();
}};

window.openCatModal = function(product, cat) {{
  const rep = REPORTS.find(r => r.product === product);
  if (!rep) return;
  currentModalCases = (rep.cases || []).filter(c => c.c === cat);
  const failedCnt = currentModalCases.filter(c => c.st === 'failed').length;
  modalFailedOnly = failedCnt > 0;
  document.getElementById('modalTitle').textContent = `${{rep.display_name}} — Category: ${{cat}}`;
  document.getElementById('modalSub').textContent = `${{currentModalCases.length - failedCnt}} / ${{currentModalCases.length}} passed (${{failedCnt}} failed)`;
  document.getElementById('modalFullLink').href = rep.detail_url;
  document.getElementById('modalSearch').value = '';
  document.getElementById('modalBg').classList.add('open');
  renderModalCases();
}};

document.getElementById('modalClose').addEventListener('click', () => document.getElementById('modalBg').classList.remove('open'));
document.getElementById('modalBg').addEventListener('click', e => {{ if (e.target.id === 'modalBg') e.target.classList.remove('open'); }});
document.getElementById('modalSearch').addEventListener('input', renderModalCases);
document.getElementById('mFilterFail').addEventListener('click', () => {{ modalFailedOnly = true; renderModalCases(); }});
document.getElementById('mFilterAll').addEventListener('click', () => {{ modalFailedOnly = false; renderModalCases(); }});

document.querySelectorAll('#tabs .tab').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#tabs .tab').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('panel-' + btn.dataset.tab).classList.add('active');
}}));

document.getElementById('themeBtn').addEventListener('click', () => {{
  const root = document.documentElement;
  const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
  root.dataset.theme = next;
  document.getElementById('themeBtn').textContent = next === 'dark' ? 'Light Mode' : 'Dark Mode';
}});

function renderAll() {{
  renderKPIs();
  renderSpecMatrix('valkey', 'panel-valkey');
  renderSpecMatrix('redis', 'panel-redis');
  renderCategoryMatrix();
}}
document.getElementById('searchProd').addEventListener('input', renderAll);
document.getElementById('modeFilter').addEventListener('change', renderAll);
document.getElementById('providerFilter').addEventListener('change', renderAll);

renderAll();
renderDiffPanel();
renderTrendsPanel();
</script>
</body>
</html>
"""
