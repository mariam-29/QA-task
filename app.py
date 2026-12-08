import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Student Exam Preprocessing", layout="wide")

# Folder the notebook writes to (run the notebook first). Put app.py next to it.
OUT = Path(__file__).parent / "outputs"


@st.cache_data
def load():
    report = json.loads((OUT / "validation_report.json").read_text(encoding="utf-8"))
    cleaned = pd.read_csv(OUT / "student_exam_cleaned.csv")
    encoded = pd.read_csv(OUT / "student_exam_encoded.csv")
    review = pd.read_csv(OUT / "rows_for_review.csv", keep_default_na=False)
    audit = pd.read_csv(OUT / "cleaning_audit.csv")
    return report, cleaned, encoded, review, audit


if not (OUT / "validation_report.json").exists():
    st.error(f"Can't find {OUT}. Run the notebook first so it creates the outputs/ folder.")
    st.stop()

report, cleaned, encoded, review, audit = load()

st.title("Student Exam Data — Cleaning, Missing Values & Encoding")
st.caption("Results from Student_Exam_Preprocessing.ipynb")

# ---------- Top metrics ----------
c = st.columns(5)
c[0].metric("Original rows", f"{report['original_rows']:,}")
c[1].metric("Duplicates removed", f"{report['exact_duplicates_removed']:,}")
c[2].metric("Rows for review", f"{report['outcome_rows_for_review']:,}")
c[3].metric("Cleaned rows", f"{report['retained_rows']:,}")
c[4].metric("Checks passed", f"{sum(report['checks'].values())}/{len(report['checks'])}")

tabs = st.tabs(["Overview", "Missing data", "Distributions", "Encoding",
                "Review rows", "Audit", "Validation", "Data"])

# ---------- Overview ----------
with tabs[0]:
    l, r = st.columns(2)
    with l:
        st.subheader("Train / test split")
        st.dataframe(pd.DataFrame({
            "split": ["train", "test"],
            "rows": [report["train_rows"], report["test_rows"]],
        }), hide_index=True)
        st.write(f"Seed: `{report['random_seed']}` · Encoded predictors: "
                 f"`{report['encoded_predictor_columns']}`")
    with r:
        st.subheader("Quality notes (need source context)")
        st.dataframe(pd.Series(report["quality_notes_requiring_source_context"],
                               name="rows").to_frame())
    st.subheader("Observed outcome thresholds")
    st.json(report["observed_outcome_thresholds"], expanded=False)
    st.subheader("Package versions")
    st.dataframe(pd.Series(report["versions"], name="version").to_frame())

# ---------- Missing data ----------
with tabs[1]:
    miss = pd.Series(report["pre_imputation_missing_by_column"], name="missing")
    miss = miss[miss > 0].sort_values(ascending=False)
    miss_df = miss.to_frame()
    miss_df["missing_%"] = (100 * miss_df["missing"] / report["retained_rows"] + 0).round(2)
    st.subheader("Missing predictors before imputation")
    st.bar_chart(miss_df["missing_%"])
    st.dataframe(miss_df)

    st.subheader("Deletion strategies vs. what we did")
    n = report["retained_rows"]
    st.dataframe(pd.DataFrame([
        {"strategy": "Retain valid-outcome rows + impute (chosen)", "rows": n, "retained_%": 100.0},
        {"strategy": "Drop every row with a missing value", "rows": 57141, "retained_%": 57.18},
        {"strategy": "Drop rows missing attendance only", "rows": 90040, "retained_%": 90.09},
    ]), hide_index=True)

    st.subheader("Training-derived fill values")
    st.dataframe(pd.Series(report["training_fill_values"], name="fill value")
                 .astype(str).to_frame())

    st.subheader("KNN vs median imputation (attendance, 80 hidden values)")
    st.dataframe(pd.DataFrame({
        "method": ["KNN, five neighbors", "Training-sample median"],
        "MAE (percentage points)": [5.806, 5.821],
    }), hide_index=True)

# ---------- Distributions ----------
with tabs[2]:
    png = OUT / "data_quality_overview.png"
    if png.exists():
        st.image(str(png), caption="Data quality overview (from notebook)")

    l, r = st.columns(2)
    with l:
        st.subheader("Exam score distribution")
        counts, edges = np.histogram(cleaned["exam_score"], bins=30)
        st.bar_chart(pd.DataFrame({"students": counts},
                                  index=np.round(edges[:-1], 1)))
    with r:
        st.subheader("Exam score by gender")
        st.dataframe(cleaned.groupby("gender")["exam_score"].describe().round(2))

    st.subheader("Study hours vs exam score (2,500-row sample)")
    st.scatter_chart(cleaned.sample(2500, random_state=report["random_seed"]),
                     x="study_hours_per_day", y="exam_score")

# ---------- Encoding ----------
with tabs[3]:
    st.subheader("Ordinal mappings")
    for col, mapping in report["ordinal_mappings"].items():
        st.write(f"**{col}**: " + " < ".join(f"{k} ({v})" for k, v in mapping.items()))
    st.subheader("Nominal features (get_dummies, drop_first=True)")
    st.dataframe(pd.DataFrame({
        "nominal_column": list(report["nominal_training_levels"]),
        "training_categories": [", ".join(v) for v in report["nominal_training_levels"].values()],
        "omitted_reference": [v[0] for v in report["nominal_training_levels"].values()],
    }), hide_index=True)
    st.subheader("Excluded from model features")
    st.write(", ".join(f"`{c}`" for c in report["excluded_model_features"]))
    st.subheader("Encoded table preview")
    st.dataframe(encoded.head(100))

# ---------- Review rows ----------
with tabs[4]:
    st.subheader(f"{len(review)} rows set aside (invalid or conflicting outcomes)")
    st.dataframe(review[["source_csv_row", "student_id", "exam_score", "performance_grade",
                         "pass_status", "review_reason"]])
    st.download_button("Download rows_for_review.csv", review.to_csv(index=False),
                       "rows_for_review.csv")

# ---------- Audit ----------
with tabs[5]:
    only_hits = st.checkbox("Only show issues that affected something", value=True)
    view = audit[audit["affected_rows_or_cells"] > 0] if only_hits else audit
    stage = st.multiselect("Stage", sorted(audit["stage"].unique()),
                           default=sorted(audit["stage"].unique()))
    st.dataframe(view[view["stage"].isin(stage)], hide_index=True)

# ---------- Validation ----------
with tabs[6]:
    checks = pd.DataFrame({"check": report["checks"].keys(),
                           "passed": report["checks"].values()})
    st.success(f"All {len(checks)} checks passed.") if checks["passed"].all() \
        else st.error("Some checks failed.")
    st.write(f"Source SHA-256: `{report['source_sha256']}`")
    st.dataframe(checks, hide_index=True)

# ---------- Data ----------
with tabs[7]:
    which = st.radio("Dataset", ["Cleaned", "Encoded"], horizontal=True)
    df = cleaned if which == "Cleaned" else encoded
    st.dataframe(df.head(1000))
    st.caption("Showing first 1,000 rows.")
    st.download_button(f"Download {which.lower()} CSV", df.to_csv(index=False),
                       f"student_exam_{which.lower()}.csv")
