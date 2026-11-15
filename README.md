# Portfolio Statements

Consolidates mutual-fund portfolio summaries from AMC PDFs using OpenAI extraction and renders a dated HTML report.

## Layout

- `data/input/pdf/`: source PDF statements.
- `data/staging/portfolio_raw.json`: latest raw PDF/OpenAI extraction.
- `data/curated/portfolio_summary.json`: reviewed JSON used for reports.
- `output/`: CSV and dated HTML reports.
- `docs/specification.md`: canonical extraction and reporting rules.
- `scripts/generate_portfolio.py`: full PDF extraction pipeline.
- `scripts/render_html.py`: HTML-only renderer; it never changes JSON.

## Commands

From the project root with the virtual environment available:

```powershell
$line = Get-Content .env | Where-Object { $_ -match '^\s*OPENAI_API_KEY\s*=' } | Select-Object -First 1
$env:OPENAI_API_KEY = ($line -replace '^\s*OPENAI_API_KEY\s*=\s*', '').Trim().Trim('"').Trim("'")
$modelLine = Get-Content .env | Where-Object { $_ -match '^\s*OPENAI_MODEL\s*=' } | Select-Object -First 1
if ($modelLine) { $env:OPENAI_MODEL = ($modelLine -replace '^\s*OPENAI_MODEL\s*=\s*', '').Trim().Trim('"').Trim("'") }
.\.venv\Scripts\python.exe -m scripts.generate_portfolio
```

The full pipeline reads every PDF, writes raw extraction to `data/staging`, preserves an existing curated JSON, and renders the report from curated data.

To render HTML from a manually corrected curated JSON:

```powershell
.\.venv\Scripts\python.exe -m scripts.render_html
```

Do not run the full pipeline when you only want to preserve manual JSON corrections.
