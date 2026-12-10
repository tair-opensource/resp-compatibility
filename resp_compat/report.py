"""Interactive HTML dashboard, detail pages, history trends, and Shields.io badge generator."""

from __future__ import annotations

import datetime
import html as html_lib
import json
import os
import re
from typing import Any, Dict, List, Optional

from resp_compat.logos import (
    ALL_LOGOS,
    IMAGE_LOGOS,
    PROVIDER_META,
    render_logo_svg,
    resolve_product_logo_key,
    resolve_product_url,
)
from resp_compat.version import (
    REDIS_REPORT_VERSIONS,
    VALKEY_REPORT_VERSIONS,
)

MAX_HISTORY_DAYS = 90
REPORT_SCHEMA_VERSION = "2.0"
DEFAULT_THEME = "light"
DEFAULT_SPEC = "valkey"
PROVIDER_ORDER = (
    "opensource",
    "aliyun",
    "aws",
    "azure",
    "gcp",
    "tencent",
    "volcengine",
    "huawei",
)
SPEC_BASELINE_PRODUCTS = {
    "valkey": ("Valkey", "ValkeyCluster"),
    "redis": ("Redis", "RedisCluster"),
}


def filter_reports_for_spec(reports: List[Dict[str, Any]], spec: str = DEFAULT_SPEC) -> List[Dict[str, Any]]:
    """Filter reports for a spec track.

    In Valkey Spec, when a cloud provider already offers a Valkey product for
    the same deployment mode (standalone/cluster), omit its sibling Redis
    product (e.g. AliyunRedis, TencentRedis) while keeping open-source Redis
    and clouds without a Valkey offering (e.g. Volcengine) for comparison.
    """
    if spec != "valkey":
        return list(reports)
    cloud_valkey_keys = {
        (r.get("provider", "opensource"), r.get("mode", "standalone"))
        for r in reports
        if r.get("provider", "opensource") != "opensource"
        and "valkey" in str(r.get("product", "")).lower()
    }
    out: List[Dict[str, Any]] = []
    for r in reports:
        prov = r.get("provider", "opensource")
        mode = r.get("mode", "standalone")
        prod = str(r.get("product", "")).lower()
        if (
            prov != "opensource"
            and (prov, mode) in cloud_valkey_keys
            and "redis" in prod
            and "valkey" not in prod
        ):
            continue
        out.append(r)
    return out


def sort_reports(reports: List[Dict[str, Any]], spec: str = DEFAULT_SPEC) -> List[Dict[str, Any]]:
    """Deterministically sort reports: standalone before cluster, OSS baseline first, then clouds."""
    provider_order = {p: idx for idx, p in enumerate(PROVIDER_ORDER)}
    primary = "Redis" if spec == "redis" else "Valkey"
    secondary = "Valkey" if spec == "redis" else "Redis"

    def sort_key(r: Dict[str, Any]):
        prov = r.get("provider", "custom")
        p_ord = provider_order.get(prov, 99)
        m_ord = 0 if r.get("mode", "standalone") == "standalone" else 1
        name = r.get("product", "")
        if prov == "opensource":
            if name in (primary, f"{primary}Cluster"):
                top_ord = 0
            elif name in (secondary, f"{secondary}Cluster"):
                top_ord = 1
            else:
                top_ord = 2
        else:
            top_ord = 2
        return (m_ord, p_ord, top_ord, name.lower())

    return sorted(reports, key=sort_key)


def _safe_slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "unknown"


def load_result_files(
    input_dir: str,
    fallback_data_json: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Load all *.json SuiteRunReport files from a directory (recursively).

    When `fallback_data_json` (a path or list of paths, e.g. previous
    `gh-pages:data.json` snapshots newest-first) is supplied, any cloud provider
    whose current CI run produced zero result files retains its newest valid
    published reports with their original `timestamp_utc`.
    """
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

    # Preserve newest valid reports for any provider that produced 0 files in this run
    fallback_paths: List[str] = []
    if isinstance(fallback_data_json, str) and fallback_data_json:
        fallback_paths = [fallback_data_json]
    elif isinstance(fallback_data_json, (list, tuple)):
        fallback_paths = [p for p in fallback_data_json if isinstance(p, str) and p]

    for fb_path in fallback_paths:
        if not os.path.exists(fb_path):
            continue
        try:
            with open(fb_path, "r", encoding="utf-8") as f:
                prev_data = json.load(f)
            present_providers = {r.get("provider", "opensource") for r in dedup.values()}
            for prev_rep in prev_data.get("reports", []):
                prod = prev_rep.get("product")
                prov = prev_rep.get("provider", "opensource")
                if not prod or prod in dedup or prov in present_providers:
                    continue
                # Expand compact dashboard case keys back to canonical format if needed
                cases = []
                for c in prev_rep.get("cases", []):
                    if "name" in c:
                        cases.append(c)
                    else:
                        cases.append(
                            {
                                "name": c.get("n", ""),
                                "category": c.get("c", "other"),
                                "since": c.get("s", "1.0.0"),
                                "spec": c.get("sp", "both"),
                                "valkey_since": c.get("vs"),
                                "protocol": c.get("p", 2),
                                "status": c.get("st", "failed"),
                                "reason": c.get("r"),
                                "failed_command": c.get("fc"),
                                "duration_ms": c.get("ms", 0),
                                "commands": [],
                            }
                        )
                restored = dict(prev_rep)
                restored["cases"] = cases
                dedup[prod] = restored
                print(f"[report] Preserved previous report for {prod} from {fb_path} (provider={prov} had no fresh run)")
        except Exception as exc:
            print(f"[report] Skipping fallback_data_json {fb_path}: {exc}")

    return sort_reports(list(dedup.values()), spec=DEFAULT_SPEC)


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
            "message": f"V9.2 {v92:.1f}% | R7.2 {r72:.1f}% | R8.12 {r812:.1f}%",
            "color": _badge_color(v92),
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
    provider = rep.get("provider", "opensource")
    mode = rep.get("mode", "standalone")
    display_name = rep.get("display_name", rep["product"])

    logo_key = resolve_product_logo_key(rep["product"], provider)
    logo_svg = render_logo_svg(logo_key, size=34)
    product_url = resolve_product_url(rep["product"], provider)
    prov_meta = PROVIDER_META.get(provider, {"label": provider.title(), "color": "#475569", "bg": "rgba(71,85,105,0.10)"})
    prov_logo_svg = render_logo_svg(provider if provider in ALL_LOGOS else "opensource", size=14)
    if product_url:
        prov_badge_html = (
            f'<a class="prov-badge" href="{html_lib.escape(product_url)}" target="_blank" rel="noopener" '
            f'title="{html_lib.escape(product_url)}">{prov_logo_svg}{html_lib.escape(prov_meta["label"])} &#8599;</a>'
        )
    else:
        prov_badge_html = f'<span class="prov-badge">{prov_logo_svg}{html_lib.escape(prov_meta["label"])}</span>'

    cases = rep.get("cases", [])
    executed = [c for c in cases if c.get("status") != "skipped"]
    failed = [c for c in executed if c.get("status") == "failed"]
    passed = [c for c in executed if c.get("status") == "passed"]
    pass_rate = (100.0 * len(passed) / len(executed)) if executed else 0.0
    categories = sorted({c.get("category", "other") for c in executed})
    cat_options = "".join(
        f'<option value="{html_lib.escape(cat)}">{html_lib.escape(cat.replace("_", " "))}</option>'
        for cat in categories
    )

    rows_html: List[str] = []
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
            f'<td><span class="cat-chip">{html_lib.escape(c.get("category", "other"))}</span></td>'
            f'<td class="num">{r_since}</td>'
            f'<td class="num">{v_since}</td>'
            f'<td class="num">RESP{c.get("protocol", 2)}</td>'
            f'<td class="num">{c.get("duration_ms", 0):.1f} ms</td>'
            f'<td class="detail-cell">'
            + (
                f'<div class="err-box"><strong>Cmd:</strong> <code>{failed_cmd}</code><br><strong>Reason:</strong> {reason_html}</div>'
                if st == "failed"
                else f'<details><summary>Commands ({len(c.get("commands", []))})</summary><code>{cmd_preview}</code></details>'
            )
            + "</td></tr>"
        )

    page = f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_lib.escape(display_name)} — RESP Compatibility Details</title>
<style>
  :root[data-theme="light"] {{
    --bg:#f6f8fc; --card:#ffffff; --elev:#f8fafc; --border:#e2e8f0;
    --text:#0f172a; --muted:#64748b; --pass:#15803d; --pass-bg:#dcfce7;
    --fail:#b91c1c; --fail-bg:#fee2e2; --accent:#2563eb; --shadow:0 6px 24px rgba(15,23,42,.06);
  }}
  :root[data-theme="dark"] {{
    --bg:#0b1120; --card:#111827; --elev:#1e293b; --border:#273549;
    --text:#f1f5f9; --muted:#94a3b8; --pass:#34d399; --pass-bg:rgba(16,185,129,.18);
    --fail:#f87171; --fail-bg:rgba(239,68,68,.18); --accent:#38bdf8; --shadow:0 10px 30px rgba(0,0,0,.35);
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
  .wrap {{ max-width:1440px; margin:0 auto; padding:24px 20px 56px; }}
  a {{ color:var(--accent); text-decoration:none; font-weight:500; }}
  a:hover {{ text-decoration:underline; }}
  .top-card {{ background:var(--card); border:1px solid var(--border); border-radius:16px; padding:22px 24px; margin-bottom:20px; box-shadow:var(--shadow); display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:16px; }}
  .brand-row {{ display:flex; align-items:center; gap:14px; margin-top:8px; }}
  .logo-lg {{ width:52px; height:52px; border-radius:14px; background:var(--elev); border:1px solid var(--border); display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; box-shadow:0 2px 8px rgba(15,23,42,.06); }}
  .title-h1 {{ margin:0; font-size:24px; letter-spacing:-0.02em; display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
  .ver-pill {{ font-size:13px; font-weight:600; color:var(--muted); background:var(--elev); border:1px solid var(--border); padding:2px 10px; border-radius:999px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }}
  .prov-badge {{ display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:600; border:1px solid {prov_meta['color']}44; background:{prov_meta['bg']}; color:{prov_meta['color']}; }}
  .meta {{ color:var(--muted); font-size:13px; margin-top:6px; display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
  .stat-strip {{ display:flex; gap:10px; flex-wrap:wrap; }}
  .stat-box {{ background:var(--elev); border:1px solid var(--border); border-radius:12px; padding:10px 16px; min-width:105px; text-align:center; }}
  .stat-box .k {{ font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; font-weight:600; }}
  .stat-box .v {{ font-size:20px; font-weight:800; margin-top:2px; font-variant-numeric:tabular-nums; }}
  .controls {{ display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:16px; }}
  input, select, button {{ background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:9px; padding:8px 13px; font-size:13px; cursor:pointer; transition:all .15s; }}
  button:hover, select:hover {{ border-color:var(--accent); }}
  button.active {{ border-color:var(--accent); background:rgba(37,99,235,.10); color:var(--accent); font-weight:700; }}
  .table-card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; overflow:hidden; box-shadow:var(--shadow); }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ padding:10px 12px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }}
  th {{ background:var(--elev); color:var(--muted); font-weight:700; font-size:12px; text-transform:uppercase; letter-spacing:.03em; }}
  .num {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12px; white-space:nowrap; }}
  .pill {{ display:inline-block; padding:2px 9px; border-radius:999px; font-size:11px; font-weight:700; }}
  .pill.pass {{ background:var(--pass-bg); color:var(--pass); }}
  .pill.fail {{ background:var(--fail-bg); color:var(--fail); }}
  .cat-chip {{ display:inline-block; padding:2px 8px; border-radius:6px; background:var(--elev); border:1px solid var(--border); font-size:11px; color:var(--muted); font-weight:600; }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12px; word-break:break-word; }}
  .err-box {{ background:var(--fail-bg); border:1px solid var(--fail); color:var(--fail); padding:8px 10px; border-radius:8px; font-size:12px; }}
  .detail-cell {{ max-width:460px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="top-card">
    <div>
      <div><a href="../index.html">&larr; Back to Compatibility Matrix</a></div>
      <div class="brand-row">
        <span class="logo-lg">{logo_svg}</span>
        <div>
          <h1 class="title-h1">{html_lib.escape(display_name)} <span class="ver-pill">{html_lib.escape(str(version_str))}</span></h1>
          <div class="meta">
            {prov_badge_html}
            <span>Mode: <strong>{html_lib.escape(mode)}</strong></span>
            <span>&middot;</span>
            <span>Tested: {html_lib.escape(rep.get('timestamp_utc', ''))}</span>
          </div>
        </div>
      </div>
    </div>
    <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <div class="stat-strip">
        <div class="stat-box"><div class="k">Pass Rate</div><div class="v" style="color:var(--pass)">{pass_rate:.1f}%</div></div>
        <div class="stat-box"><div class="k">Passed</div><div class="v" style="color:var(--pass)">{len(passed)}</div></div>
        <div class="stat-box"><div class="k">Failed</div><div class="v" style="color:var(--fail)">{len(failed)}</div></div>
      </div>
      <button id="themeBtn">Dark Mode</button>
    </div>
  </div>
  <div class="controls">
    <input id="q" type="search" placeholder="Filter by test name or command..." style="min-width:280px">
    <select id="catSel"><option value="all">All Categories ({len(categories)})</option>{cat_options}</select>
    <button class="fbtn active" data-f="all">All ({len(executed)})</button>
    <button class="fbtn" data-f="fail">Failed ({len(failed)})</button>
    <button class="fbtn" data-f="pass">Passed ({len(passed)})</button>
  </div>
  <div class="table-card">
    <table>
      <thead>
        <tr><th>Status</th><th>Test Case</th><th>Category</th><th>Redis Since</th><th>Valkey Since</th><th>Proto</th><th>Time</th><th>Details</th></tr>
      </thead>
      <tbody id="tb">{''.join(rows_html)}</tbody>
    </table>
  </div>
</div>
<script>
const rows = Array.from(document.querySelectorAll('#tb tr'));
let statusFilter = 'all';
function apply() {{
  const q = document.getElementById('q').value.trim().toLowerCase();
  const cat = document.getElementById('catSel').value;
  for (const r of rows) {{
    const okStatus = statusFilter === 'all' || r.dataset.status === statusFilter;
    const okCat = cat === 'all' || r.dataset.cat === cat;
    const okQ = !q || r.textContent.toLowerCase().includes(q);
    r.style.display = (okStatus && okCat && okQ) ? '' : 'none';
  }}
}}
document.getElementById('q').addEventListener('input', apply);
document.getElementById('catSel').addEventListener('change', apply);
document.querySelectorAll('.fbtn').forEach(b => b.addEventListener('click', () => {{
  document.querySelectorAll('.fbtn').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  statusFilter = b.dataset.f;
  apply();
}}));
document.getElementById('themeBtn').addEventListener('click', () => {{
  const root = document.documentElement;
  const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
  root.dataset.theme = next;
  document.getElementById('themeBtn').textContent = next === 'dark' ? 'Light Mode' : 'Dark Mode';
}});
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
    # Enforce canonical deterministic order regardless of caller input order
    reports = sort_reports(reports, spec=DEFAULT_SPEC)
    r_versions = redis_versions or REDIS_REPORT_VERSIONS
    v_versions = valkey_versions or VALKEY_REPORT_VERSIONS

    detail_links: Dict[str, str] = {}
    for rep in reports:
        detail_links[rep["product"]] = _write_detail_page(output_dir, rep)
    _write_badges(output_dir, reports)

    history = update_history(reports, existing_history_path=existing_history_path)
    with open(os.path.join(output_dir, "history.json"), "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    generated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    dashboard_data = {
        "schema_version": REPORT_SCHEMA_VERSION,
        "default_theme": DEFAULT_THEME,
        "default_spec": DEFAULT_SPEC,
        "provider_order": list(PROVIDER_ORDER),
        "spec_baselines": {k: list(v) for k, v in SPEC_BASELINE_PRODUCTS.items()},
        "generated_utc": generated_utc,
        "redis_versions": r_versions,
        "valkey_versions": v_versions,
        "reports": [
            {
                "product": rep["product"],
                "display_name": rep.get("display_name", rep["product"]),
                "provider": rep.get("provider", "opensource"),
                "logo_key": resolve_product_logo_key(rep["product"], rep.get("provider", "opensource")),
                "product_url": resolve_product_url(rep["product"], rep.get("provider", "opensource")),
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

    embedded_json = json.dumps(dashboard_data, separators=(",", ":")).replace("</", "<\\/")
    logos_json = json.dumps(ALL_LOGOS, separators=(",", ":")).replace("</", "<\\/")
    image_logos_json = json.dumps(IMAGE_LOGOS, separators=(",", ":")).replace("</", "<\\/")
    providers_json = json.dumps(PROVIDER_META, separators=(",", ":")).replace("</", "<\\/")

    index_html = _render_index_html(embedded_json, logos_json, image_logos_json, providers_json, generated_utc)
    index_path = os.path.join(output_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_html)

    with open(os.path.join(output_dir, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    return index_path


def _render_index_html(
    embedded_json: str,
    logos_json: str,
    image_logos_json: str,
    providers_json: str,
    generated_utc: str,
) -> str:
    valkey_hero_svg = render_logo_svg("valkey", size=34)
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RESP Compatibility Matrix — Valkey &amp; Redis Ecosystem Benchmark</title>
<meta name="description" content="Automated daily RESP compatibility matrix benchmarked against Valkey (7.2–9.2) and Redis (4.0–8.12) across open-source engines and cloud-managed databases.">
<style>
  :root[data-theme="dark"] {{
    color-scheme: dark;
    --bg: #0b1120;
    --bg-grad: radial-gradient(circle at 12% 0%, rgba(59, 82, 217, 0.20), transparent 42%), radial-gradient(circle at 88% 0%, rgba(14, 165, 233, 0.14), transparent 38%);
    --bg-elev: #131c2e;
    --card: #111827;
    --card-hover: #1a253a;
    --border: #25334a;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-strong: #60a5fa;
    --accent-soft: rgba(56, 189, 248, 0.14);
    --green-bg: rgba(16, 185, 129, 0.20);
    --green-fg: #34d399;
    --green-bd: rgba(52, 211, 153, 0.35);
    --lime-bg: rgba(132, 204, 22, 0.16);
    --lime-fg: #a3e635;
    --amber-bg: rgba(245, 158, 11, 0.18);
    --amber-fg: #fbbf24;
    --red-bg: rgba(239, 68, 68, 0.18);
    --red-fg: #f87171;
    --baseline-row: rgba(59, 82, 217, 0.10);
    --logo-bg: #1a2438;
    --temp-accent: #a78bfa;
    --temp-bg: rgba(167, 139, 250, 0.11);
    --temp-bd: rgba(167, 139, 250, 0.34);
    --code-bg: #070c17;
    --code-fg: #e2e8f0;
    --shadow: 0 12px 32px rgba(0, 0, 0, 0.38);
    --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.25);
  }}
  :root[data-theme="light"] {{
    color-scheme: light;
    --bg: #f6f8fc;
    --bg-grad: radial-gradient(circle at 10% 0%, rgba(59, 82, 217, 0.08), transparent 44%), radial-gradient(circle at 90% 0%, rgba(14, 165, 233, 0.08), transparent 40%);
    --bg-elev: #f8fafc;
    --card: #ffffff;
    --card-hover: #f1f5f9;
    --border: #e2e8f0;
    --text: #0f172a;
    --muted: #64748b;
    --accent: #2563eb;
    --accent-strong: #1d4ed8;
    --accent-soft: rgba(37, 99, 235, 0.10);
    --green-bg: #dcfce7;
    --green-fg: #15803d;
    --green-bd: #86efac;
    --lime-bg: #ecfccb;
    --lime-fg: #3f6212;
    --amber-bg: #fef3c7;
    --amber-fg: #b45309;
    --red-bg: #fee2e2;
    --red-fg: #b91c1c;
    --baseline-row: rgba(59, 82, 217, 0.045);
    --logo-bg: #f8fafc;
    --temp-accent: #7c3aed;
    --temp-bg: rgba(124, 58, 237, 0.065);
    --temp-bd: rgba(124, 58, 237, 0.28);
    --code-bg: #0f172a;
    --code-fg: #e2e8f0;
    --shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
    --shadow-sm: 0 2px 6px rgba(15, 23, 42, 0.05);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    background-image: var(--bg-grad);
    background-attachment: fixed;
    color: var(--text);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }}
  a {{ color: var(--accent); text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .container {{ max-width: 1560px; margin: 0 auto; padding: 26px 22px 64px; }}

  /* Hero — fixed two-row layout: top bar (title left + actions top-right) & full-width brand strip */
  header.hero {{
    display: flex;
    flex-direction: column;
    gap: 14px;
    margin-bottom: 22px;
    padding: 24px 28px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 18px;
    box-shadow: var(--shadow);
    position: relative;
    overflow: hidden;
  }}
  header.hero::before {{
    content: "";
    position: absolute;
    inset: 0 0 auto 0;
    height: 4px;
    background: linear-gradient(90deg, #3b52d9 0%, #0ea5e9 50%, #10b981 100%);
  }}
  .hero-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 18px;
    width: 100%;
  }}
  .hero-copy {{
    flex: 1 1 auto;
    min-width: 0;
  }}
  .hero-head {{ display: flex; align-items: center; gap: 14px; margin-bottom: 8px; }}
  .hero-emblem {{
    width: 48px;
    height: 48px;
    border-radius: 13px;
    background: var(--logo-bg);
    border: 1px solid var(--border);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: var(--shadow-sm);
    flex-shrink: 0;
  }}
  .hero h1 {{ margin: 0; font-size: 26px; font-weight: 800; letter-spacing: -0.025em; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .badge-live {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .06em;
    padding: 3px 10px;
    border-radius: 999px;
    background: var(--green-bg);
    color: var(--green-fg);
    border: 1px solid var(--green-bd);
  }}
  .badge-live::before {{
    content: "";
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--green-fg);
  }}
  .hero p {{ margin: 0; color: var(--muted); font-size: 14px; max-width: 860px; }}
  .logo-strip {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    width: 100%;
    padding-top: 2px;
  }}
  .strip-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    font-size: 12px;
    font-weight: 600;
    color: var(--text);
    box-shadow: var(--shadow-sm);
  }}
  .hero-actions {{
    display: flex;
    gap: 8px;
    align-items: center;
    flex-shrink: 0;
    margin-left: auto;
    white-space: nowrap;
  }}
  .btn {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 0 14px;
    height: 36px;
    line-height: 1;
    font-family: inherit;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--text);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    box-shadow: var(--shadow-sm);
    transition: all .15s ease;
  }}
  .btn:hover {{ background: var(--card-hover); text-decoration: none; border-color: var(--accent); transform: translateY(-1px); }}
  .btn-primary {{
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
    color: #ffffff;
    border-color: transparent;
    box-shadow: 0 4px 14px rgba(79, 70, 229, 0.28);
  }}
  .btn-primary:hover {{
    background: linear-gradient(135deg, #4338ca 0%, #6d28d9 100%);
    color: #ffffff;
    border-color: transparent;
    box-shadow: 0 6px 18px rgba(79, 70, 229, 0.36);
    transform: translateY(-1px);
  }}
  .btn-sm {{ height: 30px; padding: 0 11px; font-size: 12px; border-radius: 8px; }}
  .btn-ghost {{ background: transparent; box-shadow: none; }}
  .btn-danger:hover {{ border-color: var(--red-fg); color: var(--red-fg); }}

  /* KPIs */
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: var(--shadow-sm);
    position: relative;
    overflow: hidden;
  }}
  .kpi::after {{
    content: "";
    position: absolute;
    left: 0;
    top: 14px;
    bottom: 14px;
    width: 3px;
    border-radius: 0 3px 3px 0;
    background: var(--kpi-accent, var(--accent));
  }}
  .kpi .label {{ font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }}
  .kpi .val {{ font-size: 27px; font-weight: 800; margin-top: 4px; letter-spacing: -0.025em; font-variant-numeric: tabular-nums; display: flex; align-items: center; gap: 8px; }}
  .kpi .sub {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}

  /* Toolbar */
  .toolbar {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 18px; }}
  .tabs {{ display: flex; gap: 4px; flex-wrap: wrap; background: var(--card); padding: 5px; border-radius: 12px; border: 1px solid var(--border); box-shadow: var(--shadow-sm); }}
  .tab {{ border: none; background: transparent; color: var(--muted); padding: 8px 15px; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all .15s; }}
  .tab:hover {{ color: var(--text); background: var(--card-hover); }}
  .tab.active {{ background: var(--accent-soft); color: var(--accent); font-weight: 700; }}
  .filters {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  .filters input, .filters select {{
    background: var(--card);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px 13px;
    font-size: 13px;
    box-shadow: var(--shadow-sm);
    outline: none;
  }}
  .filters input:focus, .filters select:focus {{ border-color: var(--accent); }}
  #searchProd {{ min-width: 225px; }}

  /* Sections & Matrix Tables */
  .section-title {{ display: flex; align-items: center; justify-content: space-between; margin: 24px 0 10px; }}
  .section-title h2 {{ margin: 0; font-size: 17px; font-weight: 800; letter-spacing: -0.015em; display: flex; align-items: center; gap: 9px; }}
  .sec-count {{ font-size: 12px; color: var(--muted); font-weight: 600; background: var(--card); border: 1px solid var(--border); padding: 2px 9px; border-radius: 999px; }}
  .table-wrap {{ overflow-x: auto; background: var(--card); border: 1px solid var(--border); border-radius: 14px; box-shadow: var(--shadow); }}
  table.matrix {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  table.matrix th, table.matrix td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: center; white-space: nowrap; }}
  table.matrix tbody tr:last-child td {{ border-bottom: none; }}
  table.matrix th {{
    background: var(--bg-elev);
    color: var(--muted);
    font-weight: 700;
    font-size: 12px;
    letter-spacing: .02em;
    position: sticky;
    top: 0;
    z-index: 2;
  }}
  table.matrix th:first-child, table.matrix td:first-child {{
    text-align: left;
    position: sticky;
    left: 0;
    background: var(--card);
    z-index: 1;
    border-right: 1px solid var(--border);
    min-width: 310px;
    padding-left: 14px;
    padding-right: 14px;
  }}
  table.matrix th:first-child {{ background: var(--bg-elev); z-index: 3; }}
  table.matrix tbody tr.row-baseline td {{ background: var(--baseline-row); }}
  table.matrix tbody tr.row-baseline td:first-child {{ background: var(--card); box-shadow: inset 3px 0 0 #3b52d9; }}
  table.matrix tbody tr.row-baseline-redis td:first-child {{ background: var(--card); box-shadow: inset 3px 0 0 #dc382d; }}
  table.matrix tbody tr.row-temp td {{ background: var(--temp-bg); }}
  table.matrix tbody tr.row-temp td:first-child {{ background: var(--card); box-shadow: inset 3px 0 0 var(--temp-accent); }}
  table.matrix tbody tr:hover td {{ background: var(--card-hover); }}

  /* Temporary local comparison banner, pills & studio modal */
  .temp-pill {{
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: .06em;
    padding: 1.5px 6px;
    border-radius: 999px;
    color: var(--temp-accent);
    border: 1px solid var(--temp-bd);
    background: var(--temp-bg);
  }}
  .temp-remove-inline {{
    border: none;
    background: transparent;
    color: var(--muted);
    cursor: pointer;
    padding: 2px 5px;
    border-radius: 6px;
    font-size: 13px;
    line-height: 1;
    transition: all .12s ease;
  }}
  .temp-remove-inline:hover {{ color: var(--red-fg); background: var(--red-bg); }}
  .temp-banner {{
    display: none;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 18px;
    padding: 12px 16px;
    border-radius: 14px;
    background: var(--card);
    border: 1px solid var(--temp-bd);
    box-shadow: 0 6px 20px rgba(124, 58, 237, 0.08);
    position: relative;
    overflow: hidden;
  }}
  .temp-banner::before {{
    content: "";
    position: absolute;
    inset: 0 auto 0 0;
    width: 4px;
    background: linear-gradient(180deg, #4f46e5 0%, #7c3aed 100%);
  }}
  .temp-banner.active {{ display: flex; }}
  .temp-banner-left {{ display: flex; align-items: center; flex-wrap: wrap; gap: 10px; padding-left: 4px; }}
  .temp-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--temp-accent);
    box-shadow: 0 0 0 3px var(--temp-bg);
    flex-shrink: 0;
  }}
  .temp-banner-title {{ font-size: 13px; font-weight: 700; color: var(--text); }}
  .temp-banner-sub {{ font-size: 12px; color: var(--muted); }}
  .temp-chips {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .temp-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 8px 3px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    background: var(--temp-bg);
    color: var(--temp-accent);
    border: 1px solid var(--temp-bd);
  }}
  .temp-chip button {{
    border: none;
    background: transparent;
    color: inherit;
    cursor: pointer;
    padding: 0 2px;
    font-size: 14px;
    line-height: 1;
    opacity: .75;
  }}
  .temp-chip button:hover {{ opacity: 1; }}
  .temp-banner-actions {{ display: flex; gap: 7px; flex-wrap: wrap; align-items: center; }}

  /* Compare Your DB Studio Modal */
  .studio-modal {{ max-width: 780px; }}
  .studio-steps {{
    display: inline-flex;
    gap: 4px;
    padding: 4px;
    border-radius: 10px;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    margin-bottom: 18px;
  }}
  .studio-step {{
    border: none;
    background: transparent;
    color: var(--muted);
    padding: 7px 14px;
    border-radius: 7px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all .15s ease;
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }}
  .studio-step .step-num {{
    width: 18px;
    height: 18px;
    border-radius: 50%;
    font-size: 11px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: var(--border);
    color: var(--muted);
  }}
  .studio-step.active {{
    background: var(--card);
    color: var(--text);
    box-shadow: var(--shadow-sm);
  }}
  .studio-step.active .step-num {{
    background: var(--temp-accent);
    color: #fff;
  }}
  .studio-pane {{ display: none; }}
  .studio-pane.active {{ display: block; }}
  .form-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px 14px;
    margin-bottom: 14px;
  }}
  .field {{ display: flex; flex-direction: column; gap: 5px; }}
  .field label {{ font-size: 11.5px; font-weight: 700; color: var(--muted); letter-spacing: .02em; }}
  .field input, .field select {{
    width: 100%;
    background: var(--bg-elev);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 8px 11px;
    font-size: 13px;
    font-family: inherit;
    outline: none;
    transition: border-color .15s ease;
  }}
  .field input:focus, .field select:focus {{ border-color: var(--temp-accent); }}
  .pw-wrap {{ position: relative; display: flex; align-items: center; }}
  .pw-wrap input {{ padding-right: 40px; }}
  .pw-toggle {{
    position: absolute;
    right: 6px;
    border: none;
    background: transparent;
    color: var(--muted);
    cursor: pointer;
    padding: 4px 6px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
  }}
  .pw-toggle:hover {{ color: var(--text); background: var(--card-hover); }}
  .seg-group {{
    display: inline-flex;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 3px;
    gap: 2px;
    width: 100%;
  }}
  .seg-btn {{
    flex: 1;
    border: none;
    background: transparent;
    color: var(--muted);
    padding: 5.5px 8px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all .12s ease;
    white-space: nowrap;
  }}
  .seg-btn.active {{ background: var(--card); color: var(--text); box-shadow: var(--shadow-sm); }}
  .check-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    align-items: center;
    margin-bottom: 14px;
    font-size: 12.5px;
    color: var(--muted);
  }}
  .check-row label {{ display: inline-flex; align-items: center; gap: 6px; cursor: pointer; font-weight: 500; }}
  .check-row input[type="checkbox"] {{ accent-color: var(--temp-accent); width: 14px; height: 14px; cursor: pointer; }}
  .cmd-card {{
    border-radius: 12px;
    background: var(--code-bg);
    color: var(--code-fg);
    border: 1px solid rgba(148, 163, 184, 0.18);
    overflow: hidden;
    margin-bottom: 12px;
  }}
  .cmd-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: rgba(255, 255, 255, 0.04);
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  }}
  .cmd-runner-tabs {{ display: inline-flex; gap: 4px; }}
  .cmd-runner-tab {{
    border: none;
    background: transparent;
    color: #94a3b8;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
  }}
  .cmd-runner-tab.active {{ background: rgba(124, 58, 237, 0.25); color: #f8fafc; }}
  .cmd-copy-btn {{
    border: 1px solid rgba(148, 163, 184, 0.26);
    background: rgba(255, 255, 255, 0.06);
    color: #f1f5f9;
    padding: 4px 11px;
    border-radius: 7px;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all .15s ease;
  }}
  .cmd-copy-btn:hover {{ background: rgba(124, 58, 237, 0.32); border-color: rgba(167, 139, 250, 0.55); }}
  .cmd-pre {{
    margin: 0;
    padding: 13px 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 12px;
    line-height: 1.6;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-all;
    color: #e2e8f0;
  }}
  .privacy-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding-top: 4px;
  }}
  .privacy-note {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: var(--muted);
  }}
  .dropzone {{
    border: 1.5px dashed var(--temp-bd);
    border-radius: 14px;
    background: var(--temp-bg);
    padding: 30px 20px;
    text-align: center;
    cursor: pointer;
    transition: all .16s ease;
    margin-bottom: 14px;
  }}
  .dropzone:hover, .dropzone.dragover {{
    border-color: var(--temp-accent);
    background: rgba(124, 58, 237, 0.11);
    transform: translateY(-1px);
  }}
  .dropzone-icon {{
    width: 44px;
    height: 44px;
    margin: 0 auto 10px;
    border-radius: 12px;
    background: var(--card);
    border: 1px solid var(--temp-bd);
    color: var(--temp-accent);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: var(--shadow-sm);
  }}
  .dropzone h4 {{ margin: 0 0 4px; font-size: 14.5px; font-weight: 700; color: var(--text); }}
  .dropzone p {{ margin: 0; font-size: 12.5px; color: var(--muted); }}
  .paste-box {{
    width: 100%;
    min-height: 104px;
    margin-top: 8px;
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--bg-elev);
    color: var(--text);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11.5px;
    resize: vertical;
    outline: none;
  }}
  .paste-box:focus {{ border-color: var(--temp-accent); }}
  .import-alert {{
    display: none;
    padding: 10px 12px;
    border-radius: 10px;
    font-size: 12.5px;
    margin-bottom: 12px;
  }}
  .import-alert.err {{ display: block; background: var(--red-bg); color: var(--red-fg); border: 1px solid rgba(239,68,68,.28); }}
  .import-alert.ok {{ display: block; background: var(--green-bg); color: var(--green-fg); border: 1px solid var(--green-bd); }}
  @media (max-width: 640px) {{
    .form-grid {{ grid-template-columns: 1fr; }}
  }}

  /* Product identity cell with logo + provider chip */
  .prod-cell {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; }}
  .prod-main {{ display: flex; align-items: center; gap: 11px; min-width: 0; }}
  .logo-box {{
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: var(--logo-bg);
    border: 1px solid var(--border);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: var(--shadow-sm);
  }}
  .prod-name {{ font-weight: 700; color: var(--text); display: flex; align-items: center; gap: 6px; font-size: 13.5px; }}
  .prod-name a {{ color: var(--text); }}
  .prod-name a:hover {{ color: var(--accent); }}
  .prod-ver {{ font-size: 11px; color: var(--muted); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; margin-top: 1px; }}
  .baseline-pill {{
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: .05em;
    padding: 1.5px 6px;
    border-radius: 999px;
    color: var(--green-fg);
    border: 1px solid var(--green-bd);
    background: var(--green-bg);
  }}
  .prov-chip {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 999px;
    border: 1px solid var(--border);
    white-space: nowrap;
    flex-shrink: 0;
    text-decoration: none;
    transition: transform .12s ease, box-shadow .12s ease, opacity .12s ease;
  }}
  a.prov-chip:hover {{ transform: translateY(-1px); box-shadow: var(--shadow-sm); text-decoration: none; opacity: .92; }}
  .prov-chip .ext-arrow {{ font-size: 10px; opacity: .75; line-height: 1; }}
  a.strip-chip {{ color: var(--text); text-decoration: none; transition: border-color .12s ease, transform .12s ease; }}
  a.strip-chip:hover {{ border-color: var(--accent); transform: translateY(-1px); text-decoration: none; }}

  /* Score buttons */
  .cell-btn {{
    display: inline-block;
    min-width: 66px;
    padding: 5px 8px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 12px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    border: 1px solid transparent;
    cursor: pointer;
    transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease;
  }}
  .cell-btn:hover {{ transform: translateY(-1px) scale(1.04); border-color: var(--accent); box-shadow: var(--shadow-sm); }}
  .c-100 {{ background: var(--green-bg); color: var(--green-fg); }}
  .c-95 {{ background: var(--lime-bg); color: var(--lime-fg); }}
  .c-80 {{ background: var(--amber-bg); color: var(--amber-fg); }}
  .c-low {{ background: var(--red-bg); color: var(--red-fg); }}
  .c-na {{ color: var(--muted); font-size: 12px; }}

  .panel {{ display: none; }}
  .panel.active {{ display: block; }}
  .diff-controls {{ display: flex; gap: 14px; flex-wrap: wrap; align-items: center; margin-bottom: 16px; background: var(--card); padding: 14px 16px; border-radius: 14px; border: 1px solid var(--border); box-shadow: var(--shadow-sm); }}
  .diff-controls label {{ font-size: 13px; font-weight: 600; color: var(--muted); display: inline-flex; align-items: center; gap: 8px; }}
  .diff-controls select {{ background: var(--bg-elev); color: var(--text); border: 1px solid var(--border); border-radius: 9px; padding: 7px 12px; font-size: 13px; }}
  .diff-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; }}
  .diff-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px; max-height: 560px; overflow: auto; box-shadow: var(--shadow-sm); }}
  .diff-card h3 {{ margin: 0 0 10px; font-size: 14.5px; display: flex; align-items: center; gap: 8px; }}
  .diff-item {{ padding: 7px 8px; border-bottom: 1px solid var(--border); font-size: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  .chart-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 20px; box-shadow: var(--shadow); }}

  /* Modal */
  .modal-backdrop {{ display: none; position: fixed; inset: 0; background: rgba(15, 23, 42, 0.55); backdrop-filter: blur(3px); z-index: 100; align-items: center; justify-content: center; padding: 20px; }}
  .modal-backdrop.open {{ display: flex; }}
  .modal {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; width: 100%; max-width: 1040px; max-height: 86vh; display: flex; flex-direction: column; box-shadow: var(--shadow); }}
  .modal-head {{ padding: 16px 20px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
  .modal-title-wrap {{ display: flex; align-items: center; gap: 12px; }}
  .modal-body {{ padding: 16px 20px; overflow: auto; flex: 1; }}
  .case-row {{ padding: 10px 12px; border: 1px solid var(--border); border-radius: 10px; margin-bottom: 8px; background: var(--bg-elev); }}
  .case-row.failed {{ border-left: 4px solid var(--red-fg); }}
  .case-row.passed {{ border-left: 4px solid var(--green-fg); }}
  .case-top {{ display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; font-size: 13px; }}
  .case-err {{ margin-top: 6px; font-size: 12px; color: var(--red-fg); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; word-break: break-word; }}
  footer {{ margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--border); color: var(--muted); font-size: 13px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; }}
  @media (max-width: 720px) {{
    .hero-top {{ flex-wrap: wrap; }}
    .hero-actions {{ margin-left: 0; flex-wrap: wrap; }}
    table.matrix th:first-child, table.matrix td:first-child {{ min-width: 220px; }}
    .prov-chip {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div class="hero-top">
      <div class="hero-copy">
        <div class="hero-head">
          <span class="hero-emblem">{valkey_hero_svg}</span>
          <h1>RESP Compatibility Matrix <span class="badge-live">Daily Automated</span></h1>
        </div>
        <p>Continuous, automated RESP2 &amp; RESP3 compatibility benchmark with <strong>Valkey (7.2 &ndash; 9.2)</strong> and <strong>Redis (4.0 &ndash; 8.12)</strong> dual-spec baselines, covering open-source engines and managed cloud services in both Standalone and Cluster modes.</p>
      </div>
      <div class="hero-actions">
        <button class="btn btn-primary" id="compareBtn" title="Run locally and temporarily overlay your own database onto this matrix">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>
          Compare Your DB
        </button>
        <button class="btn" id="themeBtn" title="Toggle light/dark theme">Dark Mode</button>
        <a class="btn" href="data.json" target="_blank">JSON API</a>
        <a class="btn" href="https://github.com/tair-opensource/resp-compatibility" target="_blank">GitHub Repo</a>
      </div>
    </div>
    <div class="logo-strip" id="logoStrip"></div>
  </header>

  <section class="kpis" id="kpis"></section>

  <div class="temp-banner" id="tempBanner" role="status" aria-live="polite"></div>

  <div class="toolbar">
    <div class="tabs" id="tabs">
      <button class="tab active" data-tab="valkey">Valkey Spec (7.2 &ndash; 9.2)</button>
      <button class="tab" data-tab="redis">Redis Spec (4.0 &ndash; 8.12)</button>
      <button class="tab" data-tab="categories">By Category</button>
      <button class="tab" data-tab="diff">Compare Products</button>
      <button class="tab" data-tab="trends">Daily Trends</button>
    </div>
    <div class="filters">
      <input id="searchProd" type="search" placeholder="Filter database or cloud...">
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
    <div>Legend: <span class="c-100" style="padding:2px 7px;border-radius:6px;font-weight:700">100%</span> <span class="c-95" style="padding:2px 7px;border-radius:6px;font-weight:700">95–99.9%</span> <span class="c-80" style="padding:2px 7px;border-radius:6px;font-weight:700">80–94.9%</span> <span class="c-low" style="padding:2px 7px;border-radius:6px;font-weight:700">&lt;80%</span> &middot; Click any score cell for case-level diagnostics.</div>
  </footer>
</div>

<div class="modal-backdrop" id="modalBg">
  <div class="modal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <div class="modal-head">
      <div class="modal-title-wrap">
        <span class="logo-box" id="modalLogo"></span>
        <div>
          <strong id="modalTitle" style="font-size:16px"></strong>
          <div id="modalSub" style="font-size:12px;color:var(--muted)"></div>
        </div>
      </div>
      <div style="display:flex;gap:8px;align-items:center">
        <a id="modalFullLink" class="btn" href="#" target="_blank">Full Report Page</a>
        <button class="btn" id="modalClose">&times; Close</button>
      </div>
    </div>
    <div class="modal-body">
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">
        <input id="modalSearch" type="search" placeholder="Search test case..." style="background:var(--bg-elev);color:var(--text);border:1px solid var(--border);border-radius:9px;padding:7px 11px;min-width:240px">
        <button class="btn" id="mFilterFail">Failed Only</button>
        <button class="btn" id="mFilterAll">All Cases</button>
      </div>
      <div id="modalList"></div>
    </div>
  </div>
</div>

<div class="modal-backdrop" id="compareModalBg">
  <div class="modal studio-modal" role="dialog" aria-modal="true" aria-labelledby="studioTitle">
    <div class="modal-head">
      <div class="modal-title-wrap">
        <span class="logo-box" id="studioIcon"></span>
        <div>
          <strong id="studioTitle" style="font-size:16px">Compare Your Database</strong>
          <div style="font-size:12px;color:var(--muted)">Run locally in your own network, then import the JSON for a private, temporary comparison.</div>
        </div>
      </div>
      <button class="btn btn-sm" id="compareClose">&times; Close</button>
    </div>
    <div class="modal-body">
      <div class="studio-steps" role="tablist">
        <button class="studio-step active" data-step="run" role="tab" aria-selected="true"><span class="step-num">1</span>Run Locally</button>
        <button class="studio-step" data-step="import" role="tab" aria-selected="false"><span class="step-num">2</span>Import JSON Report</button>
      </div>

      <div class="studio-pane active" id="pane-run">
        <div class="form-grid">
          <div class="field">
            <label for="cbName">Database Label</label>
            <input id="cbName" type="text" value="MyDB" placeholder="e.g. StagingValkey" autocomplete="off">
          </div>
          <div class="field">
            <label>Topology</label>
            <div class="seg-group" id="cbModeGroup">
              <button type="button" class="seg-btn active" data-mode="standalone">Standalone</button>
              <button type="button" class="seg-btn" data-mode="cluster">Cluster</button>
              <button type="button" class="seg-btn" data-mode="cluster-proxy">Cluster Proxy</button>
            </div>
          </div>
          <div class="field">
            <label for="cbHost">Host / IP</label>
            <input id="cbHost" type="text" value="127.0.0.1" placeholder="127.0.0.1 or internal DNS" autocomplete="off">
          </div>
          <div class="field">
            <label for="cbPort">Port</label>
            <input id="cbPort" type="number" value="6379" min="1" max="65535">
          </div>
          <div class="field">
            <label for="cbPassword">Password (optional · stays local)</label>
            <div class="pw-wrap">
              <input id="cbPassword" type="password" placeholder="Leave blank if no auth" autocomplete="new-password">
              <button type="button" class="pw-toggle" id="cbPwToggle">Show</button>
            </div>
          </div>
          <div class="field">
            <label for="cbUsername">ACL Username (optional)</label>
            <input id="cbUsername" type="text" placeholder="Optional (e.g. default)" autocomplete="off">
          </div>
        </div>

        <div class="check-row">
          <label><input type="checkbox" id="cbSsl"> TLS / SSL (<code>--ssl</code>)</label>
          <label title="Skips acl, client, commandlog, config, lastsave, slowlog, and waitaof"><input type="checkbox" id="cbCloudSafe"> Cloud-safe mode (skip restricted admin commands)</label>
        </div>

        <div class="cmd-card">
          <div class="cmd-head">
            <div class="cmd-runner-tabs" id="cbRunnerTabs">
              <button type="button" class="cmd-runner-tab active" data-runner="docker">Docker (Recommended)</button>
              <button type="button" class="cmd-runner-tab" data-runner="python">Python CLI</button>
            </div>
            <div style="display:flex;align-items:center;gap:8px">
              <span id="cbOutHint" style="font-size:11px;color:#94a3b8;font-family:ui-monospace,SFMono-Regular,Menlo,monospace">mydb.json</span>
              <button type="button" class="cmd-copy-btn" id="cbCopyBtn">Copy Command</button>
            </div>
          </div>
          <pre class="cmd-pre" id="cbCmdOut"></pre>
        </div>
        <div id="cbDockerHint" style="font-size:11.5px;color:var(--muted);margin:-4px 0 12px">
          Tip: On macOS / Windows Docker Desktop, use <code>host.docker.internal</code> instead of <code>127.0.0.1</code> to reach a local database. Note: CTS runs write/cleanup commands — always test against a non-production instance.
        </div>

        <div class="privacy-bar">
          <span class="privacy-note">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
            Zero credentials or data sent to any server &middot; Official report is never modified
          </span>
          <button type="button" class="btn btn-primary btn-sm" id="cbGoImport">Next: Import JSON &rarr;</button>
        </div>
      </div>

      <div class="studio-pane" id="pane-import">
        <div class="import-alert" id="importAlert"></div>
        <div class="dropzone" id="dropzone" tabindex="0" role="button" aria-label="Drop JSON report files or click to browse">
          <div class="dropzone-icon">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          </div>
          <h4>Drop JSON report file(s) here, or click to browse</h4>
          <p>Accepts output from <code>--output-json</code> &middot; Overlaid in-memory for this browser tab only</p>
          <input type="file" id="fileInput" accept=".json,application/json" multiple style="display:none">
        </div>

        <details style="margin-bottom:14px">
          <summary style="cursor:pointer;font-size:12.5px;font-weight:600;color:var(--muted);user-select:none">Or paste raw JSON directly (handy over SSH)</summary>
          <textarea class="paste-box" id="pasteJson" placeholder='{{"product": "MyDB", "mode": "standalone", "summary": {{...}}, "cases": [...]}}'></textarea>
          <div style="margin-top:8px;display:flex;justify-content:flex-end">
            <button type="button" class="btn btn-sm" id="importPasteBtn">Import Pasted JSON</button>
          </div>
        </details>

        <div class="privacy-bar">
          <button type="button" class="btn btn-sm btn-ghost" id="loadSampleBtn">Preview with Sample DB</button>
          <button type="button" class="btn btn-sm" id="cbBackRun">&larr; Back to Command Builder</button>
        </div>
      </div>
    </div>
  </div>
</div>

<script id="resp-data" type="application/json">{embedded_json}</script>
<script id="resp-logos" type="application/json">{logos_json}</script>
<script id="resp-image-logos" type="application/json">{image_logos_json}</script>
<script id="resp-providers" type="application/json">{providers_json}</script>
<script id="resp-temp-seed" type="application/json">[]</script>
<script>
const DATA = JSON.parse(document.getElementById('resp-data').textContent);
const LOGOS = JSON.parse(document.getElementById('resp-logos').textContent);
const IMAGE_LOGOS = JSON.parse(document.getElementById('resp-image-logos').textContent);
const PROVIDERS = JSON.parse(document.getElementById('resp-providers').textContent);
const BASE_REPORTS = DATA.reports || [];
let TEMP_REPORTS = [];
let TEMP_SOURCE_LABEL = 'Browser-only · Official report untouched';
const TEMP_STORAGE_KEY = 'resp_compat_temp_reports_v1';
const PROVIDER_ORDER = DATA.provider_order || ['opensource','aliyun','aws','azure','gcp','tencent','volcengine','huawei'];
const SPEC_BASELINES = DATA.spec_baselines || {{ valkey: ['Valkey', 'ValkeyCluster'], redis: ['Redis', 'RedisCluster'] }};
let activeSpec = DATA.default_spec || 'valkey';

function allReports() {{
  return [...BASE_REPORTS, ...TEMP_REPORTS];
}}

function isBaselineForSpec(r, spec) {{
  if (r._temp) return false;
  const baselines = SPEC_BASELINES[spec] || SPEC_BASELINES.valkey || ['Valkey', 'ValkeyCluster'];
  return baselines.includes(r.product);
}}

function filterForSpec(items, spec) {{
  if (spec !== 'valkey') return items;
  const cloudValkeyKeys = new Set();
  BASE_REPORTS.forEach(r => {{
    if (r.provider && r.provider !== 'opensource' && String(r.product || '').toLowerCase().includes('valkey')) {{
      cloudValkeyKeys.add(`${{r.provider}}|${{r.mode || 'standalone'}}`);
    }}
  }});
  return items.filter(r => {{
    if (r._temp) return true;
    const prov = r.provider || 'opensource';
    const mode = r.mode || 'standalone';
    const prod = String(r.product || '').toLowerCase();
    if (prov !== 'opensource' && cloudValkeyKeys.has(`${{prov}}|${{mode}}`) && prod.includes('redis') && !prod.includes('valkey')) {{
      return false;
    }}
    return true;
  }});
}}

function sortForSpec(items, spec) {{
  const primary = spec === 'redis' ? 'Redis' : 'Valkey';
  const secondary = spec === 'redis' ? 'Valkey' : 'Redis';
  return [...items].sort((a, b) => {{
    const tier = r => {{
      if (isBaselineForSpec(r, spec)) return 0;
      if (r._temp) return 1;
      return 2;
    }};
    const ta = tier(a), tb = tier(b);
    if (ta !== tb) return ta - tb;
    if (a._temp && b._temp) {{
      return String(a.display_name || a.product || '').toLowerCase().localeCompare(String(b.display_name || b.product || '').toLowerCase());
    }}
    const pa = PROVIDER_ORDER.indexOf(a.provider || 'custom');
    const pb = PROVIDER_ORDER.indexOf(b.provider || 'custom');
    const pOrdA = pa === -1 ? 99 : pa;
    const pOrdB = pb === -1 ? 99 : pb;
    if (pOrdA !== pOrdB) return pOrdA - pOrdB;
    const rank = r => {{
      if (r.provider !== 'opensource') return 2;
      if (r.product === primary || r.product === primary + 'Cluster') return 0;
      if (r.product === secondary || r.product === secondary + 'Cluster') return 1;
      return 2;
    }};
    const ra = rank(a), rb = rank(b);
    if (ra !== rb) return ra - rb;
    return String(a.product || '').toLowerCase().localeCompare(String(b.product || '').toLowerCase());
  }});
}}

function parseVer(v) {{
  const m = String(v || '0.0.0').match(/(\\d+)(?:\\.(\\d+))?(?:\\.(\\d+))?/);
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
function logoSvg(key, size = 22) {{
  if (IMAGE_LOGOS[key]) {{
    return `<img src="${{esc(IMAGE_LOGOS[key])}}" width="${{size}}" height="${{size}}" alt="${{esc(key)}}" loading="lazy" decoding="async" style="width:${{size}}px;height:${{size}}px;border-radius:5px;object-fit:contain;display:block" />`;
  }}
  const inner = LOGOS[key] || LOGOS.opensource || '';
  return `<svg width="${{size}}" height="${{size}}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">${{inner}}</svg>`;
}}
function productLogoKey(r) {{
  if (r._temp) return LOGOS.custom ? 'custom' : 'opensource';
  if (r.logo_key && LOGOS[r.logo_key]) return r.logo_key;
  if (r.provider && r.provider !== 'opensource' && LOGOS[r.provider]) return r.provider;
  const p = String(r.product || '').toLowerCase();
  if (p.includes('pikiwi') || p.includes('pika')) return 'pikiwidb';
  for (const k of ['valkey','dragonfly','garnet','kvrocks','pikiwidb','volcengine','tencent','aliyun','aws','azure','gcp','huawei','redis']) {{
    if (p.includes(k)) return k;
  }}
  return 'opensource';
}}
function providerChip(r) {{
  if (r._temp) {{
    const style = 'color:var(--temp-accent);background:var(--temp-bg);border-color:var(--temp-bd)';
    const pid = esc(r.product);
    return `<span style="display:inline-flex;align-items:center;gap:4px;flex-shrink:0"><span class="prov-chip" style="${{style}}">${{logoSvg('custom', 14)}}<span>Temporary</span></span><button type="button" class="temp-remove-inline" title="Remove temporary database" onclick="removeTempReport('${{pid}}')">&times;</button></span>`;
  }}
  const provider = r.provider || 'opensource';
  const meta = PROVIDERS[provider] || {{ label: provider || 'Custom', color: '#64748b', bg: 'rgba(100,116,139,0.10)' }};
  const iconKey = LOGOS[provider] ? provider : 'opensource';
  const style = `color:${{meta.color}};background:${{meta.bg}};border-color:${{meta.color}}38`;
  if (r.product_url) {{
    return `<a class="prov-chip" href="${{esc(r.product_url)}}" target="_blank" rel="noopener" title="${{esc(r.product_url)}}" style="${{style}}">${{logoSvg(iconKey, 14)}}<span>${{esc(meta.label)}}</span><span class="ext-arrow" aria-hidden="true">&#8599;</span></a>`;
  }}
  return `<span class="prov-chip" style="${{style}}">${{logoSvg(iconKey, 14)}}<span>${{esc(meta.label)}}</span></span>`;
}}

function initProviderFilterAndStrip() {{
  const sel = document.getElementById('providerFilter');
  const seenProvs = new Set();
  BASE_REPORTS.forEach(r => {{ if (r.provider && r.provider !== 'opensource') seenProvs.add(r.provider); }});
  for (const p of seenProvs) {{
    const meta = PROVIDERS[p] || {{ label: p }};
    const opt = document.createElement('option');
    opt.value = 'prov:' + p;
    opt.textContent = meta.label;
    sel.appendChild(opt);
  }}

  // Build crisp ecosystem logo strip in the hero (official reports only)
  const seenBrands = new Map();
  BASE_REPORTS.forEach(r => {{
    const k = productLogoKey(r);
    if (!seenBrands.has(k)) {{
      const label = r.provider !== 'opensource'
        ? (PROVIDERS[r.provider]?.label || r.provider)
        : r.display_name.replace(/ Cluster$/i, '');
      seenBrands.set(k, {{ label, url: r.product_url || '' }});
    }}
  }});
  document.getElementById('logoStrip').innerHTML = Array.from(seenBrands.entries())
    .map(([k, info]) => info.url
      ? `<a class="strip-chip" href="${{esc(info.url)}}" target="_blank" rel="noopener" title="${{esc(info.url)}}">${{logoSvg(k, 16)}}<span>${{esc(info.label)}}</span></a>`
      : `<span class="strip-chip">${{logoSvg(k, 16)}}<span>${{esc(info.label)}}</span></span>`)
    .join('');
}}

function filteredReports() {{
  const q = document.getElementById('searchProd').value.trim().toLowerCase();
  const mf = document.getElementById('modeFilter').value;
  const pf = document.getElementById('providerFilter').value;
  return allReports().filter(r => {{
    if (mf !== 'all' && r.mode !== mf) return false;
    if (!r._temp) {{
      if (pf === 'opensource' && r.provider !== 'opensource') return false;
      if (pf === 'cloud' && r.provider === 'opensource') return false;
      if (pf.startsWith('prov:') && r.provider !== pf.slice(5)) return false;
    }}
    const provLabel = r._temp ? 'temporary local custom' : (PROVIDERS[r.provider]?.label || r.provider || '');
    if (q && !(`${{r.product}} ${{r.display_name}} ${{r.provider}} ${{provLabel}} ${{r.detected_version||''}}`).toLowerCase().includes(q)) return false;
    return true;
  }});
}}

function renderKPIs(spec = activeSpec) {{
  const visible = filterForSpec(BASE_REPORTS, spec);
  const oss = visible.filter(r => r.provider === 'opensource').length;
  const cloud = visible.length - oss;
  const standaloneCnt = visible.filter(r => r.mode === 'standalone').length;
  const clusterCnt = visible.filter(r => r.mode === 'cluster').length;
  const maxCases = visible.reduce((m, r) => Math.max(m, (r.cases||[]).length), 0);
  const catCnt = visible.reduce((m, r) => Math.max(m, Object.keys(r.summary?.categories || {{}}).length), 0);
  const isRedisSpec = spec === 'redis';
  const latestVer = isRedisSpec
    ? (DATA.redis_versions || ['8.12.0']).slice(-1)[0]
    : (DATA.valkey_versions || ['9.2.0']).slice(-1)[0];
  const latestLabel = isRedisSpec ? `Redis ${{shortVer(latestVer)}}` : `Valkey ${{shortVer(latestVer)}}`;
  const baselineLogo = isRedisSpec ? logoSvg('redis', 24) : logoSvg('valkey', 24);
  const baselineAccent = isRedisSpec ? '#dc382d' : '#3b52d9';
  const fullPassCnt = visible.filter(r => (r.summary?.[spec]?.[latestVer]?.rate || 0) >= 100).length;
  const tempSuffix = TEMP_REPORTS.length ? ` <span class="temp-pill">+${{TEMP_REPORTS.length}} TEMP</span>` : '';
  document.getElementById('kpis').innerHTML = `
    <div class="kpi" style="--kpi-accent:#3b52d9"><div class="label">Databases Tested</div><div class="val">${{visible.length}}${{tempSuffix}}</div><div class="sub">${{standaloneCnt}} Standalone &middot; ${{clusterCnt}} Cluster (${{oss}} OSS, ${{cloud}} Cloud)</div></div>
    <div class="kpi" style="--kpi-accent:${{baselineAccent}}"><div class="label">Active Spec Baseline</div><div class="val">${{baselineLogo}}${{latestLabel}}</div><div class="sub">Valkey 7.2&ndash;9.2 &middot; Redis 4.0&ndash;8.12</div></div>
    <div class="kpi" style="--kpi-accent:#8b5cf6"><div class="label">Active CTS Cases</div><div class="val">${{maxCases.toLocaleString()}}</div><div class="sub">${{catCnt}} Categories &middot; RESP2 + RESP3</div></div>
    <div class="kpi" style="--kpi-accent:#10b981"><div class="label">100% ${{latestLabel}}</div><div class="val">${{fullPassCnt}}</div><div class="sub">Engines passing all ${{latestLabel}} tests</div></div>
  `;
}}

function renderTempBanner() {{
  const banner = document.getElementById('tempBanner');
  if (!TEMP_REPORTS.length) {{
    banner.classList.remove('active');
    banner.innerHTML = '';
    return;
  }}
  const chips = TEMP_REPORTS.map(r => {{
    const ver = r.detected_version || r.configured_version || 'custom';
    const pid = esc(r.product);
    return `<span class="temp-chip">${{esc(r.display_name)}} <span style="opacity:.75">(${{esc(ver)}})</span><button type="button" title="Remove" onclick="removeTempReport('${{pid}}')">&times;</button></span>`;
  }}).join('');
  banner.innerHTML = `
    <div class="temp-banner-left">
      <span class="temp-dot" aria-hidden="true"></span>
      <div>
        <div class="temp-banner-title">Temporary Local View &middot; ${{TEMP_REPORTS.length}} custom database${{TEMP_REPORTS.length > 1 ? 's' : ''}}</div>
        <div class="temp-banner-sub">${{esc(TEMP_SOURCE_LABEL)}}</div>
      </div>
      <div class="temp-chips">${{chips}}</div>
    </div>
    <div class="temp-banner-actions">
      <button type="button" class="btn btn-sm" onclick="openCompareModal('import')">+ Add JSON</button>
      <button type="button" class="btn btn-sm" id="shareTempBtn" onclick="copyTempShareLink()">Share Link</button>
      <button type="button" class="btn btn-sm" onclick="exportTempHtml()">Export HTML</button>
      <button type="button" class="btn btn-sm btn-danger" onclick="clearTempReports()">Clear</button>
    </div>
  `;
  banner.classList.add('active');
}}

function prodNameLinkHtml(r) {{
  if (r._temp) {{
    return `<a href="#" onclick="event.preventDefault();openTempDetailPage('${{esc(r.product)}}')" title="Open temporary detail report">${{esc(r.display_name)}}</a>`;
  }}
  return `<a href="${{esc(r.detail_url)}}">${{esc(r.display_name)}}</a>`;
}}

function renderSpecMatrix(spec, containerId) {{
  const versions = spec === 'redis' ? DATA.redis_versions : DATA.valkey_versions;
  const list = filterForSpec(filteredReports(), spec);
  const standalone = sortForSpec(list.filter(r => r.mode === 'standalone'), spec);
  const cluster = sortForSpec(list.filter(r => r.mode === 'cluster'), spec);

  function makeTable(title, items) {{
    if (!items.length) return '';
    const ths = versions.map(v => `<th>${{shortVer(v)}}</th>`).join('');
    const rows = items.map(r => {{
      const verLabel = r.detected_version || r.configured_version || 'latest';
      const specMap = (r.summary && r.summary[spec]) || {{}};
      const tds = versions.map(v => {{
        const s = specMap[v];
        if (!s || !s.total) return `<td><span class="c-na">&mdash;</span></td>`;
        const cls = rateClass(s.rate);
        return `<td><button class="cell-btn ${{cls}}" title="${{s.passed}}/${{s.total}} passed (${{s.failed}} failed)" onclick="openCellModal('${{esc(r.product)}}','${{spec}}','${{v}}')">${{s.rate.toFixed(1)}}%</button></td>`;
      }}).join('');
      const isBaseline = isBaselineForSpec(r, spec);
      const pillHtml = isBaseline
        ? `<span class="baseline-pill">BASELINE</span>`
        : (r._temp ? `<span class="temp-pill">TEMP</span>` : '');
      const rowCls = isBaseline
        ? (spec === 'redis' ? 'row-baseline row-baseline-redis' : 'row-baseline row-baseline-valkey')
        : (r._temp ? 'row-temp' : '');
      const lKey = productLogoKey(r);
      return `<tr class="${{rowCls}}">
        <td>
          <div class="prod-cell">
            <div class="prod-main">
              <span class="logo-box">${{logoSvg(lKey, 22)}}</span>
              <div>
                <div class="prod-name">${{prodNameLinkHtml(r)}}${{pillHtml}}</div>
                <div class="prod-ver">${{esc(verLabel)}} &middot; ${{r.duration_sec}}s</div>
              </div>
            </div>
            ${{providerChip(r)}}
          </div>
        </td>
        ${{tds}}
      </tr>`;
    }}).join('');
    return `
      <div class="section-title"><h2>${{title}} <span class="sec-count">${{items.length}} databases</span></h2></div>
      <div class="table-wrap"><table class="matrix"><thead><tr><th>Database / Detected Version</th>${{ths}}</tr></thead><tbody>${{rows}}</tbody></table></div>
    `;
  }}

  const html = makeTable('Standalone Databases', standalone) + makeTable('Cluster Databases', cluster);
  document.getElementById(containerId).innerHTML = html || '<p style="color:var(--muted)">No matching databases found.</p>';
}}

function renderCategoryMatrix() {{
  const list = sortForSpec(filteredReports(), activeSpec);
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
    const lKey = productLogoKey(r);
    const tds = cats.map(c => {{
      const s = cmap[c];
      if (!s || !s.total) return `<td><span class="c-na">&mdash;</span></td>`;
      return `<td><button class="cell-btn ${{rateClass(s.rate)}}" title="${{s.passed}}/${{s.total}} passed" onclick="openCatModal('${{esc(r.product)}}','${{esc(c)}}')">${{s.rate.toFixed(0)}}%</button></td>`;
    }}).join('');
    const pill = r._temp ? `<span class="temp-pill">TEMP</span>` : '';
    const rowCls = r._temp ? 'row-temp' : '';
    return `<tr class="${{rowCls}}">
      <td>
        <div class="prod-cell">
          <div class="prod-main">
            <span class="logo-box">${{logoSvg(lKey, 20)}}</span>
            <div>
              <div class="prod-name">${{prodNameLinkHtml(r)}}${{pill}}</div>
              <div class="prod-ver">${{esc(r.mode)}} &middot; ${{esc(r.detected_version || r.configured_version)}}</div>
            </div>
          </div>
          ${{providerChip(r)}}
        </div>
      </td>
      ${{tds}}
    </tr>`;
  }}).join('');
  document.getElementById('panel-categories').innerHTML = `
    <div class="section-title"><h2>Compatibility by Command Category <span class="sec-count">${{cats.length}} categories</span></h2></div>
    <div class="table-wrap"><table class="matrix"><thead><tr><th>Database</th>${{ths}}</tr></thead><tbody>${{rows}}</tbody></table></div>
  `;
}}

function renderDiffPanel(preferTempProduct = null) {{
  const panel = document.getElementById('panel-diff');
  const reports = allReports();
  if (reports.length < 2) {{
    panel.innerHTML = '<p style="color:var(--muted)">Need at least 2 tested databases to compare.</p>';
    return;
  }}
  const prevA = document.getElementById('diffA')?.value;
  const prevB = document.getElementById('diffB')?.value;
  const opts = reports.map(r => `<option value="${{esc(r.product)}}">${{r._temp ? '[TEMP] ' : ''}}${{esc(r.display_name)}} (${{esc(r.mode)}} &middot; ${{esc(r.detected_version||r.configured_version)}})</option>`).join('');
  panel.innerHTML = `
    <div class="diff-controls">
      <label>Database A: <select id="diffA">${{opts}}</select></label>
      <label>Database B: <select id="diffB">${{opts}}</select></label>
    </div>
    <div id="diffOut"></div>
  `;
  const selA = document.getElementById('diffA');
  const selB = document.getElementById('diffB');
  if (prevA && reports.some(r => r.product === prevA)) selA.value = prevA;
  if (preferTempProduct && reports.some(r => r.product === preferTempProduct)) {{
    selB.value = preferTempProduct;
  }} else if (prevB && reports.some(r => r.product === prevB)) {{
    selB.value = prevB;
  }} else {{
    selB.selectedIndex = Math.min(1, reports.length - 1);
  }}
  function computeDiff() {{
    const rA = reports.find(r => r.product === selA.value);
    const rB = reports.find(r => r.product === selB.value);
    if (!rA || !rB) return;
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
    const sharedNote = (rA._sharedSummaryOnly || rB._sharedSummaryOnly)
      ? '<div style="margin-bottom:10px;font-size:12px;color:var(--muted)">Note: Shared-link previews include summary scores and top failed cases. Use <strong>Export HTML</strong> or local JSON import for full case-by-case diffing.</div>'
      : '';
    const renderItems = arr => arr.length ? arr.map(x => `<div class="diff-item"><strong>${{esc(x.n)}}</strong> <span style="color:var(--muted)">[${{esc(x.c)}}]</span>${{x.reason ? `<div style="color:var(--red-fg);margin-top:2px">${{esc(x.reason)}}</div>`:''}}</div>`).join('') : '<div style="color:var(--muted);font-size:13px">None</div>';
    document.getElementById('diffOut').innerHTML = `
      ${{sharedNote}}
      <div style="margin-bottom:12px;color:var(--muted);font-size:13px">Shared cases: <strong>${{bothPass + onlyA.length + onlyB.length + bothFail.length}}</strong> &middot; Both passed: <strong style="color:var(--green-fg)">${{bothPass}}</strong></div>
      <div class="diff-grid">
        <div class="diff-card"><h3 style="color:var(--green-fg)">${{logoSvg(productLogoKey(rA), 18)}} Passed in ${{esc(rA.display_name)}}, Failed in ${{esc(rB.display_name)}} (${{onlyA.length}})</h3>${{renderItems(onlyA)}}</div>
        <div class="diff-card"><h3 style="color:var(--accent)">${{logoSvg(productLogoKey(rB), 18)}} Passed in ${{esc(rB.display_name)}}, Failed in ${{esc(rA.display_name)}} (${{onlyB.length}})</h3>${{renderItems(onlyB)}}</div>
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
  const colors = ['#3b52d9','#dc382d','#0ea5e9','#10b981','#f59e0b','#8b5cf6','#ec4899','#14b8a6','#ea580c','#6366f1'];
  const W = 960, H = 300, P = 42;
  const xStep = entries.length > 1 ? (W - 2*P) / (entries.length - 1) : 0;
  const lines = prodNames.slice(0, 12).map((p, idx) => {{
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
      : `<polyline fill="none" stroke="${{col}}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" points="${{pts.join(' ')}}" />`;
  }}).join('');
  const legend = prodNames.slice(0, 12).map((p, idx) => `<span style="display:inline-flex;align-items:center;gap:6px;margin:0 12px 6px 0;font-size:12px;font-weight:600"><span style="width:10px;height:10px;border-radius:50%;background:${{colors[idx%colors.length]}};display:inline-block"></span>${{esc(p)}}</span>`).join('');
  panel.innerHTML = `
    <div class="chart-card">
      <h3 style="margin:0 0 10px;font-size:15px">Valkey 9.2 Compatibility Trend (${{entries.length}} daily snapshots)</h3>
      <div style="margin-bottom:12px;display:flex;flex-wrap:wrap">${{legend}}</div>
      <svg viewBox="0 0 ${{W}} ${{H}}" style="width:100%;max-height:320px;background:var(--bg-elev);border-radius:10px;border:1px solid var(--border)">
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
let currentModalReport = null;

function renderModalCases() {{
  const q = document.getElementById('modalSearch').value.trim().toLowerCase();
  const list = currentModalCases.filter(c => {{
    if (modalFailedOnly && c.st !== 'failed') return false;
    if (q && !(`${{c.n}} ${{c.c}} ${{c.r||''}} ${{c.fc||''}}`).toLowerCase().includes(q)) return false;
    return true;
  }});
  list.sort((a,b) => (a.st === 'failed' ? 0 : 1) - (b.st === 'failed' ? 0 : 1) || a.n.localeCompare(b.n));
  const emptyMsg = currentModalReport?._sharedSummaryOnly && !currentModalCases.length
    ? '<p style="color:var(--muted)">Shared URL previews include failed cases only (zero failures in this slice).</p>'
    : '<p style="color:var(--muted)">No matching test cases.</p>';
  document.getElementById('modalList').innerHTML = list.length ? list.map(c => `
    <div class="case-row ${{c.st}}">
      <div class="case-top">
        <div><strong>${{esc(c.n)}}</strong> <span style="color:var(--muted)">[${{esc(c.c)}} &middot; RESP${{c.p}} &middot; since ${{esc(c.s)}}]</span></div>
        <div style="font-weight:700;color:${{c.st==='passed'?'var(--green-fg)':'var(--red-fg)'}}">${{c.st.toUpperCase()}} (${{c.ms}}ms)</div>
      </div>
      ${{c.st==='failed' ? `<div class="case-err">${{c.fc ? `Cmd: ${{esc(c.fc)}} | ` : ''}}${{esc(c.r)}}</div>` : ''}}
    </div>
  `).join('') : emptyMsg;
}}

function configureModalFullLink(rep) {{
  const link = document.getElementById('modalFullLink');
  if (rep._temp) {{
    link.href = '#';
    link.textContent = 'Open Temp Report ↗';
    link.onclick = e => {{ e.preventDefault(); openTempDetailPage(rep.product); }};
  }} else {{
    link.href = rep.detail_url;
    link.textContent = 'Full Report Page';
    link.onclick = null;
  }}
}}

window.openCellModal = function(product, spec, version) {{
  const rep = allReports().find(r => r.product === product);
  if (!rep) return;
  currentModalReport = rep;
  currentModalCases = (rep.cases || []).filter(c => {{
    if (spec === 'redis') {{
      if (c.sp === 'valkey') return false;
      return verLe(c.s, version);
    }} else {{
      if (c.sp === 'redis' && !c.vs) return false;
      return verLe(c.vs || c.s, version);
    }}
  }});
  const specSlice = rep.summary?.[spec]?.[version];
  const failedCnt = specSlice ? specSlice.failed : currentModalCases.filter(c => c.st === 'failed').length;
  const totalCnt = specSlice ? specSlice.total : currentModalCases.length;
  modalFailedOnly = failedCnt > 0;
  document.getElementById('modalLogo').innerHTML = logoSvg(productLogoKey(rep), 22);
  document.getElementById('modalTitle').textContent = `${{rep.display_name}} — ${{spec.toUpperCase()}} ${{shortVer(version)}}`;
  document.getElementById('modalSub').textContent = `${{totalCnt - failedCnt}} / ${{totalCnt}} passed (${{failedCnt}} failed) · Detected: ${{rep.detected_version || rep.configured_version}}${{rep._temp ? ' · Temporary Local Report' : ''}}`;
  configureModalFullLink(rep);
  document.getElementById('modalSearch').value = '';
  document.getElementById('modalBg').classList.add('open');
  renderModalCases();
}};

window.openCatModal = function(product, cat) {{
  const rep = allReports().find(r => r.product === product);
  if (!rep) return;
  currentModalReport = rep;
  currentModalCases = (rep.cases || []).filter(c => c.c === cat);
  const catSlice = rep.summary?.categories?.[cat];
  const failedCnt = catSlice ? catSlice.failed : currentModalCases.filter(c => c.st === 'failed').length;
  const totalCnt = catSlice ? catSlice.total : currentModalCases.length;
  modalFailedOnly = failedCnt > 0;
  document.getElementById('modalLogo').innerHTML = logoSvg(productLogoKey(rep), 22);
  document.getElementById('modalTitle').textContent = `${{rep.display_name}} — Category: ${{cat}}`;
  document.getElementById('modalSub').textContent = `${{totalCnt - failedCnt}} / ${{totalCnt}} passed (${{failedCnt}} failed)${{rep._temp ? ' · Temporary Local Report' : ''}}`;
  configureModalFullLink(rep);
  document.getElementById('modalSearch').value = '';
  document.getElementById('modalBg').classList.add('open');
  renderModalCases();
}};

/* =========================================================================
   Compare Your DB — Temporary Local Overlay, Command Builder & Export Engine
   ========================================================================= */
function shellQuote(val) {{
  const bs = String.fromCharCode(92);
  return "'" + String(val).replace(/'/g, "'" + bs + "''") + "'";
}}

function sanitizeFileSlug(name) {{
  return String(name || 'mydb').trim().toLowerCase().replace(/[^a-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '') || 'mydb';
}}

let cbMode = 'standalone';
let cbRunner = 'docker';

function updateCommandPreview() {{
  const name = (document.getElementById('cbName').value || 'MyDB').trim() || 'MyDB';
  const host = (document.getElementById('cbHost').value || '127.0.0.1').trim() || '127.0.0.1';
  const port = (document.getElementById('cbPort').value || '6379').trim() || '6379';
  const password = document.getElementById('cbPassword').value || '';
  const username = (document.getElementById('cbUsername').value || '').trim();
  const ssl = document.getElementById('cbSsl').checked;
  const cloudSafe = document.getElementById('cbCloudSafe').checked;
  const slug = sanitizeFileSlug(name);
  const outFile = `${{slug}}.json`;
  document.getElementById('cbOutHint').textContent = outFile;

  const args = [
    `--host ${{shellQuote(host)}}`,
    `--port ${{port}}`,
  ];
  if (username) args.push(`--username ${{shellQuote(username)}}`);
  if (password) args.push(`--password ${{shellQuote(password)}}`);
  if (cbMode === 'cluster') args.push('--cluster');
  if (cbMode === 'cluster-proxy') args.push('--cluster-proxy');
  if (ssl) args.push('--ssl');
  args.push(`--product ${{shellQuote(name)}}`);
  args.push(`--provider ${{cloudSafe ? 'managed' : 'custom'}}`);
  args.push('--spec all');

  let cmd = '';
  const cont = ' ' + String.fromCharCode(92) + '\\n  ';
  if (cbRunner === 'docker') {{
    const isLocalHost = host === '127.0.0.1' || host === 'localhost' || host === '::1';
    const netFlag = isLocalHost ? '--network host ' : '';
    args.push(`--output-json /out/${{outFile}}`);
    cmd = `docker run --rm ${{netFlag}}-v "$PWD:/out"${{cont}}ghcr.io/tair-opensource/resp-compatibility${{cont}}${{args.join(' ')}}`;
    document.getElementById('cbDockerHint').style.display = 'block';
  }} else {{
    args.push(`--output-json ${{outFile}}`);
    cmd = `python3 resp_compatibility.py --testfile cts.json${{cont}}${{args.join(' ')}}`;
    document.getElementById('cbDockerHint').style.display = 'none';
  }}
  document.getElementById('cbCmdOut').textContent = cmd;
}}

function setImportAlert(msg, kind) {{
  const el = document.getElementById('importAlert');
  if (!msg) {{
    el.className = 'import-alert';
    el.textContent = '';
    return;
  }}
  el.className = 'import-alert ' + kind;
  el.textContent = msg;
}}

function setStudioStep(step) {{
  document.querySelectorAll('.studio-step').forEach(b => {{
    const active = b.dataset.step === step;
    b.classList.toggle('active', active);
    b.setAttribute('aria-selected', active ? 'true' : 'false');
  }});
  document.querySelectorAll('.studio-pane').forEach(p => p.classList.toggle('active', p.id === 'pane-' + step));
  setImportAlert('', '');
}}

window.openCompareModal = function(initialStep = 'run') {{
  document.getElementById('studioIcon').innerHTML = logoSvg('custom', 22);
  setStudioStep(initialStep);
  updateCommandPreview();
  document.getElementById('compareModalBg').classList.add('open');
}};

function closeCompareModal() {{
  document.getElementById('compareModalBg').classList.remove('open');
}}

function normalizeCaseItem(c) {{
  if (!c || typeof c !== 'object') return null;
  if ('n' in c && 'st' in c) {{
    if (c.st === 'skipped') return null;
    return {{
      n: String(c.n || ''),
      c: String(c.c || 'other'),
      s: String(c.s || '1.0.0'),
      sp: String(c.sp || 'both'),
      vs: c.vs ?? null,
      p: Number(c.p || 2),
      st: c.st === 'passed' ? 'passed' : 'failed',
      r: c.r ?? null,
      fc: c.fc ?? null,
      ms: Number(c.ms || 0),
    }};
  }}
  if (c.status === 'skipped') return null;
  return {{
    n: String(c.name || ''),
    c: String(c.category || 'other'),
    s: String(c.since || '1.0.0'),
    sp: String(c.spec || 'both'),
    vs: c.valkey_since ?? null,
    p: Number(c.protocol || 2),
    st: c.status === 'passed' ? 'passed' : 'failed',
    r: c.reason ?? null,
    fc: c.failed_command ?? null,
    ms: Number(c.duration_ms || 0),
  }};
}}

function uniqueTempProductId(baseName) {{
  const clean = String(baseName || 'MyDB').trim().replace(/[^a-zA-Z0-9._ -]+/g, '') || 'MyDB';
  const taken = new Set(allReports().map(r => r.product));
  if (!taken.has(clean)) return clean;
  let candidate = `${{clean}}-local`;
  let idx = 2;
  while (taken.has(candidate)) {{
    candidate = `${{clean}}-local-${{idx++}}`;
  }}
  return candidate;
}}

function normalizeImportedReport(raw, fallbackName = 'MyDB') {{
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {{
    throw new Error('JSON must be a report object produced by --output-json.');
  }}
  const summary = raw.summary;
  if (!summary || typeof summary !== 'object' || (!summary.valkey && !summary.redis && !summary.overall)) {{
    throw new Error('Missing valid "summary" object (expected redis / valkey / overall sections).');
  }}
  const rawName = String(raw.display_name || raw.product || fallbackName).trim() || fallbackName;
  const prodId = uniqueTempProductId(raw.product || rawName);
  const mode = String(raw.mode || 'standalone').toLowerCase() === 'cluster' ? 'cluster' : 'standalone';
  const cases = Array.isArray(raw.cases) ? raw.cases.map(normalizeCaseItem).filter(Boolean) : [];
  return {{
    product: prodId,
    display_name: rawName,
    provider: 'custom',
    logo_key: 'custom',
    product_url: '',
    mode,
    configured_version: String(raw.configured_version || 'local'),
    detected_version: raw.detected_version ? String(raw.detected_version) : null,
    timestamp_utc: raw.timestamp_utc || new Date().toISOString(),
    duration_sec: Number(raw.duration_sec || 0),
    detail_url: '#',
    summary,
    cases,
    _temp: true,
    _sharedSummaryOnly: Boolean(raw._sharedSummaryOnly),
  }};
}}

function persistTempReports() {{
  try {{
    if (TEMP_REPORTS.length) {{
      sessionStorage.setItem(TEMP_STORAGE_KEY, JSON.stringify(TEMP_REPORTS));
    }} else {{
      sessionStorage.removeItem(TEMP_STORAGE_KEY);
    }}
  }} catch (_e) {{
    // Ignore sessionStorage quota limits gracefully
  }}
}}

function addTempReportsFromPayload(parsed, fallbackName = 'MyDB', sourceLabel = null) {{
  let items = [];
  if (Array.isArray(parsed)) {{
    items = parsed;
  }} else if (parsed && Array.isArray(parsed.reports)) {{
    items = parsed.reports;
  }} else {{
    items = [parsed];
  }}
  if (!items.length) throw new Error('No report entries found in JSON.');
  const added = [];
  for (const item of items) {{
    const norm = normalizeImportedReport(item, fallbackName);
    TEMP_REPORTS.push(norm);
    added.push(norm);
  }}
  if (sourceLabel) TEMP_SOURCE_LABEL = sourceLabel;
  persistTempReports();
  renderAll();
  renderTempBanner();
  renderDiffPanel(added[added.length - 1]?.product || null);
  return added;
}}

window.removeTempReport = function(product) {{
  TEMP_REPORTS = TEMP_REPORTS.filter(r => r.product !== product);
  if (!TEMP_REPORTS.length) {{
    TEMP_SOURCE_LABEL = 'Browser-only · Official report untouched';
    if (window.location.hash.startsWith('#temp=')) {{
      history.replaceState(null, '', window.location.pathname + window.location.search);
    }}
  }}
  persistTempReports();
  renderAll();
  renderTempBanner();
  renderDiffPanel();
}};

window.clearTempReports = function() {{
  TEMP_REPORTS = [];
  TEMP_SOURCE_LABEL = 'Browser-only · Official report untouched';
  if (window.location.hash.startsWith('#temp=')) {{
    history.replaceState(null, '', window.location.pathname + window.location.search);
  }}
  persistTempReports();
  renderAll();
  renderTempBanner();
  renderDiffPanel();
}};

window.openTempDetailPage = function(product) {{
  const rep = TEMP_REPORTS.find(r => r.product === product);
  if (!rep) return;
  const theme = document.documentElement.dataset.theme || 'light';
  const ov = rep.summary?.overall || {{}};
  const rRows = (DATA.redis_versions || []).map(v => {{
    const s = rep.summary?.redis?.[v];
    return s ? `<tr><td>Redis ${{shortVer(v)}}</td><td>${{s.passed}}</td><td>${{s.failed}}</td><td>${{s.total}}</td><td><strong>${{s.rate.toFixed(1)}}%</strong></td></tr>` : '';
  }}).join('');
  const vRows = (DATA.valkey_versions || []).map(v => {{
    const s = rep.summary?.valkey?.[v];
    return s ? `<tr><td>Valkey ${{shortVer(v)}}</td><td>${{s.passed}}</td><td>${{s.failed}}</td><td>${{s.total}}</td><td><strong>${{s.rate.toFixed(1)}}%</strong></td></tr>` : '';
  }}).join('');
  const sortedCases = [...(rep.cases || [])].sort((a,b) => (a.st === 'failed' ? 0 : 1) - (b.st === 'failed' ? 0 : 1) || a.n.localeCompare(b.n));
  const caseHtml = sortedCases.map(c => `
    <div class="case ${{c.st}}">
      <div class="top"><strong>${{esc(c.n)}}</strong><span>[${{esc(c.c)}} &middot; RESP${{c.p}} &middot; since ${{esc(c.s)}}] &middot; <b class="${{c.st}}">${{c.st.toUpperCase()}}</b> (${{c.ms}}ms)</span></div>
      ${{c.st === 'failed' ? `<div class="err">${{c.fc ? `Cmd: ${{esc(c.fc)}} | ` : ''}}${{esc(c.r)}}</div>` : ''}}
    </div>
  `).join('');
  const doc = `<!DOCTYPE html><html lang="en" data-theme="${{theme}}"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>${{esc(rep.display_name)}} — Temporary RESP Report</title><style>
    :root[data-theme="light"]{{--bg:#f6f8fc;--card:#fff;--elev:#f8fafc;--bd:#e2e8f0;--fg:#0f172a;--mut:#64748b;--ok:#15803d;--err:#b91c1c;--acc:#7c3aed;--acc-bg:rgba(124,58,237,.08)}}
    :root[data-theme="dark"]{{--bg:#0b1120;--card:#111827;--elev:#131c2e;--bd:#25334a;--fg:#f1f5f9;--mut:#94a3b8;--ok:#34d399;--err:#f87171;--acc:#a78bfa;--acc-bg:rgba(167,139,250,.12)}}
    body{{margin:0;padding:28px 20px 60px;font-family:-apple-system,BlinkMacSystemFont,Inter,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);line-height:1.5}}
    .wrap{{max-width:1180px;margin:0 auto}}
    .banner{{padding:10px 14px;border-radius:10px;background:var(--acc-bg);border:1px solid var(--acc);color:var(--acc);font-size:13px;font-weight:600;margin-bottom:18px}}
    .card{{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:18px 20px;margin-bottom:18px}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
    table{{width:100%;border-collapse:collapse;font-size:13px}}
    th,td{{padding:7px 9px;border-bottom:1px solid var(--bd);text-align:left}}
    .case{{padding:9px 12px;border:1px solid var(--bd);border-radius:9px;margin-bottom:7px;background:var(--elev)}}
    .case.failed{{border-left:4px solid var(--err)}} .case.passed{{border-left:4px solid var(--ok)}}
    .top{{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:13px}}
    .err{{margin-top:5px;font-size:12px;color:var(--err);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-word}}
    b.passed{{color:var(--ok)}} b.failed{{color:var(--err)}}
  </style></head><body><div class="wrap">
    <div class="banner">Temporary Local Report &middot; Generated in-browser &middot; Official RESP Compatibility Matrix is unaffected</div>
    <div class="card"><h1 style="margin:0 0 6px;font-size:22px">${{esc(rep.display_name)}}</h1><div style="color:var(--mut);font-size:13px">Mode: ${{esc(rep.mode)}} &middot; Version: ${{esc(rep.detected_version || rep.configured_version)}} &middot; Overall: <strong>${{ov.passed ?? 0}} / ${{ov.total ?? 0}} (${{typeof ov.rate === 'number' ? ov.rate.toFixed(2) : '0.00'}}%)</strong> &middot; Duration: ${{rep.duration_sec}}s</div></div>
    <div class="grid">
      <div class="card"><h3 style="margin:0 0 10px">Valkey Spec Matrix</h3><table><thead><tr><th>Target</th><th>Pass</th><th>Fail</th><th>Total</th><th>Rate</th></tr></thead><tbody>${{vRows}}</tbody></table></div>
      <div class="card"><h3 style="margin:0 0 10px">Redis Spec Matrix</h3><table><thead><tr><th>Target</th><th>Pass</th><th>Fail</th><th>Total</th><th>Rate</th></tr></thead><tbody>${{rRows}}</tbody></table></div>
    </div>
    <div class="card"><h3 style="margin:0 0 12px">Executed Cases (${{sortedCases.length}})</h3>${{caseHtml || '<p style="color:var(--mut)">No individual case records available in this preview.</p>'}}</div>
  </div></body></html>`;
  const blob = new Blob([doc], {{ type: 'text/html;charset=utf-8' }});
  const url = URL.createObjectURL(blob);
  window.open(url, '_blank', 'noopener');
}};

function bytesToBase64Url(bytes) {{
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '');
}}

function base64UrlToBytes(str) {{
  const b64 = str.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((str.length + 3) % 4);
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}}

async function encodeTempShareHash(reports) {{
  const compact = reports.map(r => ({{
    product: r.product,
    display_name: r.display_name,
    mode: r.mode,
    configured_version: r.configured_version,
    detected_version: r.detected_version,
    timestamp_utc: r.timestamp_utc,
    duration_sec: r.duration_sec,
    summary: r.summary,
    cases: (r.cases || []).filter(c => c.st === 'failed').slice(0, 80),
    _sharedSummaryOnly: true,
  }}));
  const rawBytes = new TextEncoder().encode(JSON.stringify(compact));
  if (typeof CompressionStream !== 'undefined') {{
    const cs = new CompressionStream('gzip');
    const w = cs.writable.getWriter();
    w.write(rawBytes);
    w.close();
    const compressed = new Uint8Array(await new Response(cs.readable).arrayBuffer());
    return 'gz:' + bytesToBase64Url(compressed);
  }}
  return 'raw:' + bytesToBase64Url(rawBytes);
}}

async function decodeTempShareHash(token) {{
  if (token.startsWith('gz:') && typeof DecompressionStream !== 'undefined') {{
    const bytes = base64UrlToBytes(token.slice(3));
    const ds = new DecompressionStream('gzip');
    const w = ds.writable.getWriter();
    w.write(bytes);
    w.close();
    const plain = await new Response(ds.readable).text();
    return JSON.parse(plain);
  }}
  const payload = token.startsWith('raw:') ? token.slice(4) : token;
  return JSON.parse(new TextDecoder().decode(base64UrlToBytes(payload)));
}}

window.copyTempShareLink = async function() {{
  if (!TEMP_REPORTS.length) return;
  const btn = document.getElementById('shareTempBtn');
  try {{
    const encoded = await encodeTempShareHash(TEMP_REPORTS);
    const url = `${{window.location.origin}}${{window.location.pathname}}${{window.location.search}}#temp=${{encoded}}`;
    history.replaceState(null, '', `#temp=${{encoded}}`);
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      await navigator.clipboard.writeText(url);
    }}
    if (btn) {{
      const prev = btn.textContent;
      btn.textContent = 'Link Copied ✓';
      setTimeout(() => {{ if (btn) btn.textContent = prev; }}, 2200);
    }}
  }} catch (err) {{
    alert('Could not create share link: ' + err.message);
  }}
}};

window.exportTempHtml = function() {{
  if (!TEMP_REPORTS.length) return;
  const clone = document.documentElement.cloneNode(true);
  // Clear dynamic containers and any sensitive inputs so exported HTML hydrates cleanly with zero credential leakage
  ['kpis', 'logoStrip', 'tempBanner', 'panel-valkey', 'panel-redis', 'panel-categories', 'panel-diff', 'panel-trends', 'modalList'].forEach(id => {{
    const el = clone.querySelector('#' + id);
    if (el) el.innerHTML = '';
  }});
  const pwInput = clone.querySelector('#cbPassword');
  if (pwInput) {{ pwInput.value = ''; pwInput.setAttribute('value', ''); }}
  const cmdPre = clone.querySelector('#cbCmdOut');
  if (cmdPre) cmdPre.textContent = '';
  clone.querySelectorAll('.modal-backdrop').forEach(m => m.classList.remove('open'));
  const tempBanner = clone.querySelector('#tempBanner');
  if (tempBanner) tempBanner.classList.remove('active');
  const seed = clone.querySelector('#resp-temp-seed');
  if (seed) {{
    seed.textContent = JSON.stringify(TEMP_REPORTS).replace(/<\\//g, '<\\\\/');
  }}
  const html = '<!DOCTYPE html>\\n' + clone.outerHTML;
  const blob = new Blob([html], {{ type: 'text/html;charset=utf-8' }});
  const a = document.createElement('a');
  const slug = sanitizeFileSlug(TEMP_REPORTS[0].display_name || 'temp');
  a.href = URL.createObjectURL(blob);
  a.download = `resp-compatibility-${{slug}}-temp.html`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}};

function buildSampleTempReport() {{
  const ref = BASE_REPORTS.find(r => r.mode === 'standalone' && (r.cases || []).length) || BASE_REPORTS[0];
  const sampleCases = (ref?.cases || []).map((c, idx) => {{
    const fail = (c.sp === 'valkey' && verLe('9.0.0', c.vs || c.s)) || (c.c === 'vector_set') || (idx % 17 === 0 && c.st === 'passed');
    return fail
      ? {{ ...c, st: 'failed', r: `ERR unknown command '${{(c.n || 'cmd').split(' ')[0]}}' (sample preview)`, fc: c.n }}
      : {{ ...c, st: 'passed', r: null, fc: null }};
  }});
  function calcSpecSummary(spec, versions) {{
    const out = {{}};
    for (const ver of versions) {{
      let total = 0, passed = 0, failed = 0;
      for (const c of sampleCases) {{
        if (spec === 'redis') {{
          if (c.sp === 'valkey' || !verLe(c.s, ver)) continue;
        }} else {{
          if ((c.sp === 'redis' && !c.vs) || !verLe(c.vs || c.s, ver)) continue;
        }}
        total++;
        if (c.st === 'passed') passed++; else failed++;
      }}
      out[ver] = {{ total, passed, failed, rate: total ? Number((passed / total * 100).toFixed(2)) : 0 }};
    }}
    return out;
  }}
  const categories = {{}};
  for (const c of sampleCases) {{
    const b = categories[c.c] || (categories[c.c] = {{ total: 0, passed: 0, failed: 0 }});
    b.total++;
    if (c.st === 'passed') b.passed++; else b.failed++;
  }}
  for (const k of Object.keys(categories)) {{
    const b = categories[k];
    b.rate = b.total ? Number((b.passed / b.total * 100).toFixed(2)) : 0;
  }}
  const passedAll = sampleCases.filter(c => c.st === 'passed').length;
  const totalAll = sampleCases.length;
  return {{
    product: 'SampleLocalDB',
    display_name: 'SampleLocalDB',
    provider: 'custom',
    mode: 'standalone',
    configured_version: '7.2',
    detected_version: '7.2.4-sample',
    duration_sec: 14.2,
    summary: {{
      overall: {{ total: totalAll, passed: passedAll, failed: totalAll - passedAll, skipped: 0, rate: totalAll ? Number((passedAll / totalAll * 100).toFixed(2)) : 0 }},
      redis: calcSpecSummary('redis', DATA.redis_versions || []),
      valkey: calcSpecSummary('valkey', DATA.valkey_versions || []),
      categories,
    }},
    cases: sampleCases,
  }};
}}

async function handleImportedFiles(fileList) {{
  setImportAlert('', '');
  const files = Array.from(fileList || []);
  if (!files.length) return;
  let totalAdded = 0;
  try {{
    for (const file of files) {{
      const text = await file.text();
      const parsed = JSON.parse(text);
      const fallback = file.name.replace(/\\.json$/i, '') || 'MyDB';
      const added = addTempReportsFromPayload(parsed, fallback, 'Browser-only · Official report untouched');
      totalAdded += added.length;
    }}
    closeCompareModal();
    if (totalAdded > 0) {{
      document.getElementById('tempBanner')?.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
    }}
  }} catch (err) {{
    setImportAlert(`Import failed: ${{err.message}}`, 'err');
  }}
}}

async function hydrateTemporaryReports() {{
  // 1. Offline exported HTML seed
  try {{
    const seedEl = document.getElementById('resp-temp-seed');
    const seeded = seedEl ? JSON.parse(seedEl.textContent || '[]') : [];
    if (Array.isArray(seeded) && seeded.length) {{
      addTempReportsFromPayload(seeded, 'SnapshotDB', 'Offline temporary HTML snapshot · Official report untouched');
      return;
    }}
  }} catch (_e) {{}}

  // 2. Shared URL hash (#temp=...)
  if (window.location.hash.startsWith('#temp=')) {{
    try {{
      const decoded = await decodeTempShareHash(window.location.hash.slice(6));
      addTempReportsFromPayload(decoded, 'SharedDB', 'Shared temporary preview link · Official report untouched');
      return;
    }} catch (_e) {{}}
  }}

  // 3. Same-tab sessionStorage
  try {{
    const saved = sessionStorage.getItem(TEMP_STORAGE_KEY);
    if (saved) {{
      const parsed = JSON.parse(saved);
      if (Array.isArray(parsed) && parsed.length) {{
        addTempReportsFromPayload(parsed, 'LocalDB', 'Browser-only · Official report untouched');
      }}
    }}
  }} catch (_e) {{}}
}}

// Wire Studio Modal events
document.getElementById('compareBtn').addEventListener('click', () => openCompareModal('run'));
document.getElementById('compareClose').addEventListener('click', closeCompareModal);
document.getElementById('compareModalBg').addEventListener('click', e => {{ if (e.target.id === 'compareModalBg') closeCompareModal(); }});
document.querySelectorAll('.studio-step').forEach(btn => btn.addEventListener('click', () => setStudioStep(btn.dataset.step)));
document.getElementById('cbGoImport').addEventListener('click', () => setStudioStep('import'));
document.getElementById('cbBackRun').addEventListener('click', () => setStudioStep('run'));

['cbName', 'cbHost', 'cbPort', 'cbPassword', 'cbUsername', 'cbSsl', 'cbCloudSafe'].forEach(id => {{
  const el = document.getElementById(id);
  el.addEventListener('input', updateCommandPreview);
  el.addEventListener('change', updateCommandPreview);
}});
document.getElementById('cbPwToggle').addEventListener('click', () => {{
  const inp = document.getElementById('cbPassword');
  const btn = document.getElementById('cbPwToggle');
  const isPw = inp.type === 'password';
  inp.type = isPw ? 'text' : 'password';
  btn.textContent = isPw ? 'Hide' : 'Show';
}});
document.querySelectorAll('#cbModeGroup .seg-btn').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#cbModeGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  cbMode = btn.dataset.mode;
  updateCommandPreview();
}}));
document.querySelectorAll('#cbRunnerTabs .cmd-runner-tab').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#cbRunnerTabs .cmd-runner-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  cbRunner = btn.dataset.runner;
  updateCommandPreview();
}}));
document.getElementById('cbCopyBtn').addEventListener('click', async () => {{
  const btn = document.getElementById('cbCopyBtn');
  const cmd = document.getElementById('cbCmdOut').textContent;
  try {{
    await navigator.clipboard.writeText(cmd);
    btn.textContent = 'Copied ✓';
    setTimeout(() => {{ btn.textContent = 'Copy Command'; }}, 1800);
  }} catch (_e) {{
    btn.textContent = 'Select & Copy';
    setTimeout(() => {{ btn.textContent = 'Copy Command'; }}, 1800);
  }}
}});

const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('keydown', e => {{ if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); fileInput.click(); }} }});
fileInput.addEventListener('change', e => {{ handleImportedFiles(e.target.files); fileInput.value = ''; }});
['dragenter', 'dragover'].forEach(ev => dropzone.addEventListener(ev, e => {{ e.preventDefault(); dropzone.classList.add('dragover'); }}));
['dragleave', 'drop'].forEach(ev => dropzone.addEventListener(ev, e => {{ e.preventDefault(); dropzone.classList.remove('dragover'); }}));
dropzone.addEventListener('drop', e => handleImportedFiles(e.dataTransfer.files));

document.getElementById('importPasteBtn').addEventListener('click', () => {{
  setImportAlert('', '');
  const raw = document.getElementById('pasteJson').value.trim();
  if (!raw) {{ setImportAlert('Please paste a JSON report first.', 'err'); return; }}
  try {{
    const parsed = JSON.parse(raw);
    addTempReportsFromPayload(parsed, 'PastedDB', 'Browser-only · Official report untouched');
    document.getElementById('pasteJson').value = '';
    closeCompareModal();
  }} catch (err) {{
    setImportAlert(`Invalid JSON: ${{err.message}}`, 'err');
  }}
}});

document.getElementById('loadSampleBtn').addEventListener('click', () => {{
  try {{
    addTempReportsFromPayload(buildSampleTempReport(), 'SampleLocalDB', 'Sample temporary preview · Browser-only, official report untouched');
    closeCompareModal();
  }} catch (err) {{
    setImportAlert(`Could not load sample: ${{err.message}}`, 'err');
  }}
}});

document.getElementById('modalClose').addEventListener('click', () => document.getElementById('modalBg').classList.remove('open'));
document.getElementById('modalBg').addEventListener('click', e => {{ if (e.target.id === 'modalBg') e.target.classList.remove('open'); }});
document.getElementById('modalSearch').addEventListener('input', renderModalCases);
document.getElementById('mFilterFail').addEventListener('click', () => {{ modalFailedOnly = true; renderModalCases(); }});
document.getElementById('mFilterAll').addEventListener('click', () => {{ modalFailedOnly = false; renderModalCases(); }});
document.addEventListener('keydown', e => {{
  if (e.key === 'Escape') {{
    document.getElementById('modalBg').classList.remove('open');
    closeCompareModal();
  }}
}});

document.querySelectorAll('#tabs .tab').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#tabs .tab').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  const tab = btn.dataset.tab;
  document.getElementById('panel-' + tab).classList.add('active');
  if (tab === 'valkey' || tab === 'redis') {{
    activeSpec = tab;
    renderKPIs(activeSpec);
  }}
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

initProviderFilterAndStrip();
renderAll();
renderTempBanner();
renderDiffPanel();
renderTrendsPanel();
hydrateTemporaryReports();
</script>
</body>
</html>
"""
