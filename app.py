import base64
import json
import re
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Student Exam Preprocessing", page_icon="📊", layout="wide")

NB = Path(__file__).parent / "Student_Exam_Preprocessing.ipynb"
nb = json.loads(NB.read_text(encoding="utf-8"))

ACCENT = "#6C8EF5"

st.markdown(f"""
<style>
.block-container {{ max-width: 1150px; padding-top: 2rem; }}
.hero {{
  padding: 2.2rem 2rem; border-radius: 20px; margin-bottom: 1.5rem;
  background: linear-gradient(135deg, #1f2a5a 0%, {ACCENT} 100%); color: white;
}}
.hero h1 {{ margin: 0; font-size: 2.2rem; color: white; }}
.hero p {{ margin: .4rem 0 0; opacity: .85; font-size: 1.05rem; }}
.stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 1.8rem; }}
.stat {{
  border: 1px solid rgba(128,128,128,.25); border-radius: 16px; padding: 1rem 1.2rem;
  background: rgba(128,128,128,.07);
}}
.stat .n {{ font-size: 1.7rem; font-weight: 700; color: {ACCENT}; }}
.stat .l {{ font-size: .85rem; opacity: .7; }}
.nb-table {{ overflow-x: auto; margin: .6rem 0 1rem; border-radius: 12px;
  border: 1px solid rgba(128,128,128,.25); }}
.nb-table table {{ border-collapse: collapse; width: 100%; font-size: .85rem; }}
.nb-table th {{ background: rgba(108,142,245,.18); text-align: left; padding: 8px 12px;
  position: sticky; top: 0; }}
.nb-table td {{ padding: 7px 12px; border-top: 1px solid rgba(128,128,128,.15); }}
.nb-table tr:hover td {{ background: rgba(108,142,245,.08); }}
.concl {{ margin-top: 1rem; padding: 1rem 1.3rem; border-radius: 14px;
  background: rgba(108,142,245,.12); border-left: 5px solid {ACCENT}; }}
.concl h4 {{ margin: 0 0 .4rem; font-size: 1rem; color: {ACCENT}; }}
.concl ul {{ margin: 0; padding-left: 1.2rem; }}
.concl li {{ margin: .25rem 0; font-size: .93rem; }}
div[data-testid="stImage"] img {{ border-radius: 14px; }}
h2 {{ border-left: 5px solid {ACCENT}; padding-left: .7rem; }}
@media (max-width: 800px) {{ .stats {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>
""", unsafe_allow_html=True)

# ---------- Group cells into sections by "## " headings ----------
sections, current = [], {"title": "Introduction", "cells": []}
for cell in nb["cells"]:
    src = "".join(cell["source"])
    if cell["cell_type"] == "markdown" and src.startswith("## "):
        sections.append(current)
        current = {"title": re.sub(r"^##\s*", "", src.splitlines()[0]), "cells": []}
    current["cells"].append(cell)
sections.append(current)
sections = [s for s in sections if s["cells"]]

# ---------- Sidebar ----------
st.sidebar.title("📊 Navigate")
choice = st.sidebar.radio("Section", ["All sections"] + [s["title"] for s in sections],
                          label_visibility="collapsed")
show_code = st.sidebar.toggle("Show code", value=False)

# ---------- Hero ----------
st.markdown("""
<div class="hero">
  <h1>Student Exam Data Preprocessing</h1>
  <p>Cleaning · Missing values · Categorical encoding</p>
</div>
<div class="stats">
  <div class="stat"><div class="n">100,100</div><div class="l">original rows</div></div>
  <div class="stat"><div class="n">99,940</div><div class="l">cleaned rows</div></div>
  <div class="stat"><div class="n">41</div><div class="l">encoded predictors</div></div>
  <div class="stat"><div class="n">131</div><div class="l">validation checks passed</div></div>
</div>
""", unsafe_allow_html=True)


CONCLUSIONS = {
    "1": [
        "The file has 100,100 rows and 44 columns, all read as text so nothing was silently reinterpreted.",
        "Categories are messy: gender appears in 13 spellings (Male/male/MALE/ Male...), plus 300 'Unknown_Category' rows.",
        "Binary fields mix 1/0 with yes/no/Y/N, so they need one standard form.",
    ],
    "2": [
        "100 exact duplicate rows were removed; student IDs are unique after that, so no conflicting records.",
        "Blank and marker strings (unknown, n/a, ?, ...) became real missing values.",
        "Case and whitespace variants were merged into one canonical label; yes/no/Y/N became 1/0.",
    ],
    "3": [
        "Text like '80%', '2.9 GPA', '8 hours' and 'ninety' was parsed to numbers on the original scale.",
        "Impossible values were marked missing, not made positive: age (60), attendance (40), sleep hours (40), physical activity (40), exam score (60).",
        "60 rows had more correct answers than attempted; the correct count was blanked, not guessed.",
    ],
    "4": [
        "60 rows have invalid or conflicting outcomes (e.g. scores of -10 or 120) and were set aside for review, not fixed.",
        "99,940 rows remain. Pass/grade/level labels follow consistent thresholds (pass at 50, grades at 50/65/75/85).",
        "Worth checking with the data source: 23,069 undergraduates under 18, and stress or anxiety sitting at the max of 10 for many students.",
    ],
    "5": [
        "Most missing data is in attendance (~9.9k), time management (~9.6k), notes quality (~8.4k), GPA (~7.8k), sleep quality (~7.0k) and parent education (~6.5k).",
        "Outcome columns are clean, so the gaps are all in predictors, which is the fixable kind.",
        "Distributions look plausible after cleaning, with no arbitrary clipping needed.",
    ],
    "6": [
        "Dropping every row with any missing value keeps only 57,141 rows (57.18%), losing over 40% of the data.",
        "Dropping columns instead removes 15 of 44 columns.",
        "Decision: keep all valid-outcome rows and impute the missing predictors.",
    ],
    "7": [
        "80/20 split: 79,952 training rows and 19,988 test rows, stratified on pass/fail with seed 42.",
        "The split happens before any fill values are learned, so the test set never leaks into the imputation.",
    ],
    "8": [
        "Mean, median and mode were each shown on a separate column using training-only values: attendance mean 84.64, GPA median 2.78, age mode 17, sleep quality mode 'Fair'.",
        "Each fill removed all missing values in its column while leaving observed values untouched.",
    ],
    "9": [
        "For attendance: mean 84.64, median 84.77, most-frequent 100.0. The mode is a poor fit for a continuous value.",
        "Final choice: median for numeric predictors, mode for binary and categorical ones, all learned from training rows only.",
        "Result: 99,940 x 44 with zero missing cells. Imputed values are estimates, not recovered observations.",
    ],
    "10": [
        "KNN (5 neighbors, scaled, multi-column) scored an error of 5.806 points vs 5.821 for plain median, which is essentially no gain.",
        "So the simple median is good enough here, and KNN was kept as a demonstration only; it does not change the final dataset.",
    ],
    "11": [
        "Ordinal features (income, parent education, sleep quality, ...) use explicit order maps starting at 1, with a working inverse mapping.",
        "Nominal features (gender, school type, location, study method, device) use get_dummies with drop_first=True, with categories learned from training rows.",
        "Final table: 41 numeric predictors. IDs, outcome labels and exam-timing fields are excluded to avoid leakage.",
    ],
    "12": [
        "All validation checks pass: ranges, whole numbers, vocabularies, cross-field logic, unique IDs, row accounting and split separation.",
        "Observed valid values and outcomes are unchanged; only missing cells were filled.",
        "The source CSV checksum is identical, so the original file was never modified.",
    ],
    "13": [
        "Saved: cleaned CSV (99,940 x 44), encoded CSV (99,940 x 44), review CSV (60 rows) and audit CSV (98 entries), plus a JSON report.",
        "Files were re-read and matched the in-memory data; 131 checks passed in total.",
        "For cross-validation, refit imputers inside each fold from the pre-imputation data, not from the already imputed CSV.",
    ],
    "Interpretation": [
        "The data is technically clean under the stated assumptions, but imputed values are estimates.",
        "The 60 review rows need the original source to recover their true outcomes.",
        "Odd age/education combinations and stress/anxiety piled at 10 are source-quality questions that preprocessing can't settle.",
    ],
}


def conclusion_html(title):
    m = re.match(r"^(\d+)\.", title)
    key = m.group(1) if m else ("Interpretation" if title.startswith("Interpretation") else None)
    items = CONCLUSIONS.get(key)
    if not items:
        return None
    lis = "".join(f"<li>{i}</li>" for i in items)
    return f'<div class="concl"><h4>✅ Conclusion</h4><ul>{lis}</ul></div>'


def render_cell(cell):
    src = "".join(cell["source"])
    if cell["cell_type"] == "markdown":
        st.markdown(src)
        return
    if show_code:
        with st.expander("Code", expanded=False):
            st.code(src, language="python")
    for out in cell.get("outputs", []):
        if "text" in out:
            st.code("".join(out["text"]), language=None)
        elif "data" in out:
            d = out["data"]
            if "image/png" in d:
                st.image(base64.b64decode(d["image/png"]), use_container_width=True)
            elif "text/html" in d:
                st.html(f'<div class="nb-table">{"".join(d["text/html"])}</div>')
            elif "text/plain" in d:
                st.code("".join(d["text/plain"]), language=None)


for sec in sections:
    if choice != "All sections" and sec["title"] != choice:
        continue
    with st.container(border=True):
        for cell in sec["cells"]:
            render_cell(cell)
        html = conclusion_html(sec["title"])
        if html:
            st.html(html)
