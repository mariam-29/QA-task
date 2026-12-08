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
