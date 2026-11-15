from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import generate_portfolio as generator


def main() -> None:
	rows = json.loads(generator.JSON_PATH.read_text(encoding="utf-8"))
	generator.write_html(rows)
	print(f"Wrote {len(rows)} portfolio items to {generator.HTML_PATH}")


if __name__ == "__main__":
	main()
