from __future__ import annotations

import csv
import html
import json
import math
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pymupdf as fitz
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
INPUT_DIR = DATA_DIR / "input" / "pdf"
PASSWORD_PATH = DATA_DIR / "input" / "secrets" / "pwd.dat"
STAGING_DIR = DATA_DIR / "staging"
RAW_JSON_PATH = STAGING_DIR / "portfolio_raw.json"
CURATED_DIR = DATA_DIR / "curated"
OUTPUT_DIR = ROOT / "output"
CSV_PATH = OUTPUT_DIR / "portfolio_summary.csv"
HTML_PATH = OUTPUT_DIR / f"portfolio_summary_{datetime.now():%d%b%Y}.html"
JSON_PATH = CURATED_DIR / "portfolio_summary.json"
FIELDS = ["StatementDate", "AMC", "FolioNumber", "Scheme", "ISIN", "Units", "NAVDate", "NAV", "Cost", "CurrentValue", "Classification"]
HTML_FIELDS = ["StatementDate", "AMC", "FolioNumber", "Scheme", "Classification", "Units", "NAVDate", "NAV", "Cost", "CurrentValue"]
AMC_OVERRIDES = {
    "Aditya Birla Sun Life AMC Ltd": "Aditya Birla SL MF",
    "Axis Mutual Fund": "Axis MF",
    "Baroda BNP Paribas": "Baroda BNP Paribas MF",
    "BARODA BNP PARIBAS": "Baroda BNP Paribas MF",
    "Canara Robeco": "Canara Robeco MF",
    "DSP Mutual Fund": "DSP MF",
    "HDFC Mutual Fund": "HDFC MF",
    "HSBC": "HSBC MF",
    "ICICI Prudential Asset Management Company Limited": "ICICI Prudential MF",
    "Invesco": "Invesco MF",
    "Motilal Oswal": "Motilal Oswal MF",
    "Prism": "Jio Blackrock",
    "Kotak Mutual Fund": "Kotak MF",
    "SBI Mutual Fund": "SBI MF",
}


def read_passwords() -> list[str]:
    return [line.strip() for line in PASSWORD_PATH.read_text().splitlines() if line.strip()]


def extract_pdf_text(path: Path, passwords: list[str]) -> str:
    document = fitz.open(path)
    if document.needs_pass and not any(document.authenticate(password) for password in passwords):
        raise RuntimeError(f"Could not open password-protected PDF: {path.name}")
    text = "\n".join(page.get_text("text", sort=True) for page in document)
    if not text.strip():
        raise RuntimeError(f"No selectable text found in PDF: {path.name}")
    return text


def extract_rows_with_openai(client: OpenAI, filename: str, statement_text: str) -> list[dict[str, Any]]:
    schema = {
        "name": "portfolio_items",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {field: {"type": "string"} for field in FIELDS}, "required": FIELDS, "additionalProperties": False}}},
            "required": ["items"],
            "additionalProperties": False,
        },
    }
    prompt = f"""Extract only portfolio summary, account summary, holding summary, or summary rows from this mutual fund statement.
Ignore transaction details. Return one item per scheme. Dates must be dd-mmm-yyyy. NAVDate falls back to StatementDate when absent.
FolioNumber must discard '/' and everything after it. ISIN must be blank when unavailable. Keep numeric values as plain decimal strings without rupee symbols or commas.
AMC is the asset manager name from the statement, not the scheme name. Do not infer values that are not present.
Use the source labels exactly: a value following "NAV as on" is NAV, while a value in the Units/Unit Balance column is Units. Never interchange Units and NAV even when the numeric values look plausible.

Source file: {filename}

Statement text:
{statement_text}
"""
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
        response_format={"type": "json_schema", "json_schema": schema},
        messages=[
            {"role": "system", "content": "You extract financial statement data precisely and return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise RuntimeError(f"OpenAI returned no extraction for {filename}")
    rows = json.loads(content)["items"]
    for row in rows:
        row["FolioNumber"] = row["FolioNumber"].split("/", 1)[0].strip()
        row["ISIN"] = row["ISIN"].strip().upper()
        row["AMC"] = AMC_OVERRIDES.get(row["AMC"], row["AMC"])
        row["Classification"] = classify_scheme(row["Scheme"])
    return rows


def number(value: str) -> float:
    cleaned = re.sub(r"[^0-9.-]", "", value or "")
    return float(cleaned) if cleaned else 0.0


def classify_scheme(scheme: str) -> str:
    scheme_lower = scheme.lower()
    if "index" in scheme_lower:
        return "Index Fund"
    debt_phrases = ("short term", "medium term", "long term", "credit risk", "liquid", "bond", "debt")
    if "equity" not in scheme_lower and any(phrase in scheme_lower for phrase in debt_phrases):
        return "Debt Fund"
    return "Equity Fund"

def format_inr(value: float) -> str:
    return f"₹{value:,.2f}"


def display_value(field: str, value: Any) -> str:
    if field in {"Cost", "CurrentValue"}:
        return f"{number(str(value)):,.2f}"
    return str(value)


def pie_chart(title: str, values: dict[str, float]) -> str:
    palette = ["#0077b6", "#e76f51", "#2a9d8f", "#f4a261", "#7b2cbf", "#e9c46a", "#d1495b", "#4cc9f0", "#6a994e", "#f72585", "#577590", "#f6bd60"]
    entries = [(label, value) for label, value in sorted(values.items(), key=lambda item: item[1], reverse=True) if value > 0]
    total = sum(value for _, value in entries)
    center_x, center_y, radius = 110, 110, 92
    paths: list[str] = []
    legend: list[str] = []
    angle = -math.pi / 2
    for index, (label, value) in enumerate(entries):
        fraction = value / total if total else 0
        next_angle = angle + fraction * math.tau
        end_angle = next_angle if fraction < 0.999999 else angle + math.tau - 0.0001
        start_x = center_x + radius * math.cos(angle)
        start_y = center_y + radius * math.sin(angle)
        end_x = center_x + radius * math.cos(end_angle)
        end_y = center_y + radius * math.sin(end_angle)
        large_arc = 1 if end_angle - angle > math.pi else 0
        color = palette[index % len(palette)]
        tooltip = html.escape(f"{label}: {format_inr(value)} ({fraction:.1%})")
        paths.append(f"<path class='pie-slice' d='M {center_x} {center_y} L {start_x:.3f} {start_y:.3f} A {radius} {radius} 0 {large_arc} 1 {end_x:.3f} {end_y:.3f} Z' fill='{color}'><title>{tooltip}</title></path>")
        legend.append(f"<li><span class='legend-swatch' style='background:{color}'></span><span class='legend-label'>{html.escape(label)}</span><span class='legend-value'>{format_inr(value)} · {fraction:.1%}</span></li>")
        angle = next_angle
    return f"""<article class='chart-card'><div class='chart-heading'><h3>{html.escape(title)}</h3><span>{format_inr(total)}</span></div><div class='chart-body'><svg class='pie-chart' viewBox='0 0 220 220' role='img' aria-label='{html.escape(title)}'><circle cx='110' cy='110' r='92' fill='#152229' />{''.join(paths)}</svg><ul class='chart-legend'>{''.join(legend)}</ul></div></article>"""


def write_csv(rows: list[dict[str, Any]]) -> None:
    with CSV_PATH.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_html(rows: list[dict[str, Any]]) -> None:
    total = sum(number(row["CurrentValue"]) for row in rows)
    dates = sorted({row["StatementDate"] for row in rows})
    as_of = dates[-1] if dates else ""
    headers = "".join(f"<th scope='col'>{html.escape(field)}</th>" for field in HTML_FIELDS)
    table_rows = "\n".join("<tr>" + "".join(f"<td class='{field.lower()}'>{html.escape(display_value(field, row[field]))}</td>" for field in HTML_FIELDS) + "</tr>" for row in rows)
    classification_values: dict[str, float] = {}
    amc_values: dict[str, float] = {}
    for row in rows:
        current_value = number(row["CurrentValue"])
        classification_values[row["Classification"]] = classification_values.get(row["Classification"], 0) + current_value
        amc_values[row["AMC"]] = amc_values.get(row["AMC"], 0) + current_value
    charts = pie_chart("Portfolio valuation by Classification", classification_values) + pie_chart("Portfolio valuation by AMC", amc_values)
    generated = datetime.now().strftime("%d %b %Y, %H:%M")
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portfolio Summary</title>
<style>
:root {{ --ink:#e7edf0; --muted:#9eafb8; --line:#34464f; --paper:#1d2a31; --accent:#4cc9b0; --accent-dark:#7de2cc; --wash:#24363d; --page:#10191e; }}
* {{ box-sizing:border-box; }} body {{ margin:0; overflow-x:hidden; color:var(--ink); background:radial-gradient(circle at top right,#203c43 0,#10191e 42%,#0b1216 100%); font-family:"Avenir Next","Segoe UI",sans-serif; }}
.shell {{ max-width:1500px; margin:0 auto; padding:56px 32px 72px; }} header {{ display:flex; justify-content:space-between; gap:24px; align-items:flex-end; border-bottom:1px solid var(--ink); padding-bottom:28px; margin-bottom:28px; }}
.eyebrow {{ color:var(--accent-dark); font:700 12px/1.2 "Avenir Next","Segoe UI",sans-serif; letter-spacing:2px; text-transform:uppercase; }} h1 {{ font-size:clamp(38px,5vw,68px); line-height:.95; font-weight:500; margin:10px 0 0; }} .meta {{ color:var(--muted); font:13px/1.6 "Avenir Next","Segoe UI",sans-serif; text-align:right; }}
.overview {{ display:flex; gap:16px; margin-bottom:32px; }} .metric {{ min-width:260px; padding:20px 24px; background:var(--paper); border:1px solid var(--line); border-top:4px solid var(--accent); }} .metric-label {{ display:block; color:var(--muted); font:700 11px "Avenir Next","Segoe UI",sans-serif; letter-spacing:1.5px; text-transform:uppercase; }} .metric-value {{ display:block; color:var(--accent-dark); font:500 32px "Cascadia Code",Consolas,monospace; margin-top:10px; }}
.table-wrap {{ width:100%; overflow:visible; background:var(--paper); border:1px solid var(--line); box-shadow:0 18px 38px rgba(0,0,0,.24); }} table {{ border-collapse:collapse; table-layout:fixed; width:100%; }} th {{ background:#152229; color:var(--ink); font:700 11px "Avenir Next","Segoe UI",sans-serif; letter-spacing:1px; text-align:center; text-transform:uppercase; padding:15px 10px; overflow-wrap:anywhere; border-right:1px solid rgba(220,235,240,.12); }} td {{ border-bottom:1px solid var(--line); border-right:1px solid rgba(220,235,240,.12); padding:15px 10px; font-size:14px; overflow-wrap:anywhere; }} th:last-child,td:last-child {{ border-right:0; }} tbody tr:hover {{ background:var(--wash); }} td.scheme {{ white-space:normal; font-weight:600; }} th:nth-child(6),th:nth-child(8),th:nth-child(9),th:nth-child(10),td.units,td.nav,td.cost,td.currentvalue {{ text-align:right; }} td.units,td.nav,td.cost,td.currentvalue {{ font-family:"Cascadia Code",Consolas,monospace; font-variant-numeric:tabular-nums; }} td.currentvalue {{ color:var(--accent-dark); font-weight:700; }} tfoot td {{ background:var(--wash); border-top:2px solid var(--accent); border-bottom:0; font-weight:700; padding:18px 10px; }} footer {{ color:var(--muted); font:12px "Avenir Next","Segoe UI",sans-serif; margin-top:18px; }}
.charts {{ margin-top:40px; }} .charts-title {{ color:var(--ink); font-size:24px; font-weight:500; margin:0 0 16px; }} .chart-grid {{ display:grid; grid-template-columns:1fr; gap:20px; }} .chart-card {{ background:var(--paper); border:1px solid var(--line); padding:22px; }} .chart-heading {{ display:flex; justify-content:space-between; align-items:baseline; gap:16px; border-bottom:1px solid var(--line); padding-bottom:14px; }} .chart-heading h3 {{ margin:0; font-size:17px; font-weight:500; }} .chart-heading span {{ color:var(--accent-dark); font:13px "Cascadia Code",Consolas,monospace; white-space:nowrap; }} .chart-body {{ display:flex; align-items:center; flex-direction:column; gap:20px; padding-top:18px; }} .pie-chart {{ flex:0 0 260px; height:260px; width:260px; }} .pie-slice {{ cursor:help; transition:opacity .15s,stroke-width .15s; }} .pie-slice:hover {{ opacity:.86; stroke:#fff; stroke-width:2; }} .chart-legend {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px 18px; list-style:none; margin:0; padding:0; width:min(100%,900px); }} .chart-legend li {{ display:grid; grid-template-columns:10px minmax(0,1fr); column-gap:8px; align-items:start; font-size:12px; }} .legend-swatch {{ border-radius:2px; height:10px; margin-top:3px; width:10px; }} .legend-label {{ overflow-wrap:anywhere; }} .legend-value {{ color:var(--muted); font:11px "Cascadia Code",Consolas,monospace; grid-column:2; margin-top:2px; }}
@media (max-width:700px) {{ .shell {{ padding:32px 16px 48px; }} header {{ display:block; }} .meta {{ text-align:left; margin-top:18px; }} .overview {{ display:block; }} .metric {{ min-width:0; }} .chart-grid {{ grid-template-columns:1fr; }} .chart-body {{ align-items:center; flex-direction:column; }} .chart-legend {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
</style></head><body><main class="shell"><header><div><div class="eyebrow">Consolidated wealth view</div><h1>Portfolio Summary</h1></div><div class="meta">As of {html.escape(as_of)}<br>Generated {generated}</div></header>
<section class="overview"><div class="metric"><span class="metric-label">Current value</span><span class="metric-value">{format_inr(total)}</span></div><div class="metric"><span class="metric-label">Portfolio items</span><span class="metric-value">{len(rows)}</span></div></section>
<div class="table-wrap"><table><thead><tr>{headers}</tr></thead><tbody>{table_rows}</tbody><tfoot><tr><td colspan="9">Total Valuation</td><td class="currentvalue">{format_inr(total)}</td></tr></tfoot></table></div><section class="charts"><h2 class="charts-title">Valuation Mix</h2><div class="chart-grid">{charts}</div></section><footer>Values shown in Indian rupees. Source statements are consolidated by scheme.</footer></main></body></html>'''
    HTML_PATH.write_text(document, encoding="utf-8")


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is not set. Set it in the terminal, then run this script again.")
    OUTPUT_DIR.mkdir(exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    CURATED_DIR.mkdir(parents=True, exist_ok=True)
    client = OpenAI()
    passwords = read_passwords()
    rows: list[dict[str, Any]] = []
    for pdf_path in sorted(INPUT_DIR.glob("*.pdf")):
        rows.extend(extract_rows_with_openai(client, pdf_path.name, extract_pdf_text(pdf_path, passwords)))
    if not rows:
        raise SystemExit("No portfolio items were extracted.")
    RAW_JSON_PATH.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    if not JSON_PATH.exists():
        JSON_PATH.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    curated_rows = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    write_csv(curated_rows)
    write_html(curated_rows)
    print(f"Wrote {len(rows)} portfolio items to {HTML_PATH}")


if __name__ == "__main__":
    main()
