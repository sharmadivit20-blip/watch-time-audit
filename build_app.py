"""Embed published aggregates in a static, locally usable analysis instrument."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
template = (ROOT / "app/template.html").read_text()
data = (ROOT / "results/study.json").read_text().replace("<", "\\u003c")
(ROOT / "index.html").write_text(template.replace("__STUDY__", data), encoding="utf-8")
