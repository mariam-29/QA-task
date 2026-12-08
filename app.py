import base64
import json
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Student Exam Preprocessing", layout="wide")

NB = Path(__file__).parent / "Student_Exam_Preprocessing.ipynb"
nb = json.loads(NB.read_text(encoding="utf-8"))

show_code = st.sidebar.checkbox("Show code", value=False)

for cell in nb["cells"]:
    src = "".join(cell["source"])
    if cell["cell_type"] == "markdown":
        st.markdown(src)
        continue

    if show_code:
        st.code(src, language="python")

    for out in cell.get("outputs", []):
        if "text" in out:  # print() output
            st.text("".join(out["text"]))
        elif "data" in out:
            d = out["data"]
            if "image/png" in d:
                st.image(base64.b64decode(d["image/png"]))
            elif "text/html" in d:
                st.html("".join(d["text/html"]))
            elif "text/plain" in d:
                st.text("".join(d["text/plain"]))
