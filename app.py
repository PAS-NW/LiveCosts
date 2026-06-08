
import io
import os
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


# =========================================================
# PAS PROJECT CONTROLS - V1 PROTOTYPE
# Manual upload version
# =========================================================

st.set_page_config(
    page_title="PAS Project Controls",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAS_NAVY = "#061B35"
PAS_BLUE = "#1F6FEB"
PAS_YELLOW = "#FFD200"
PAS_GREEN = "#20A047"
PAS_AMBER = "#F2A900"
PAS_RED = "#E63946"
PAS_BG = "#F5F7FA"
PAS_CARD = "#FFFFFF"
PAS_TEXT = "#0D1B2A"


# =========================================================
# CSS
# =========================================================

st.markdown(
    f"""
    <style>
    .stApp {{
        background: {PAS_BG};
        color: {PAS_TEXT};
    }}

    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #061B35 0%, #03101F 100%);
    }}

    section[data-testid="stSidebar"] * {{
        color: white !important;
    }}

    .pas-logo {{
        font-size: 32px;
        font-weight: 900;
        letter-spacing: -1px;
        margin-bottom: 2px;
        color: white;
    }}

    .pas-logo span {{
        color: #2C80FF;
    }}

    .pas-subtitle {{
        font-size: 12px;
        letter-spacing: 1px;
        color: #C9D6E2;
        margin-bottom: 28px;
    }}

    .main-title {{
        font-size: 30px;
        font-weight: 800;
        margin-bottom: 0px;
        color: {PAS_TEXT};
    }}

    .sub-title {{
        color: #5D6D7E;
        font-size: 14px;
        margin-bottom: 20px;
    }}

    .kpi-card {{
        background: white;
        border: 1px solid #E3E9F0;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 1px 6px rgba(0,0,0,0.04);
        min-height: 116px;
    }}

    .kpi-label {{
        font-size: 12px;
        color: #4E5D6C;
        font-weight: 700;
        text-transform: uppercase;
        margin-bottom: 8px;
    }}

    .kpi-value {{
        font-size: 27px;
        font-weight: 900;
        color: {PAS_TEXT};
        margin-bottom: 6px;
    }}

    .kpi-note {{
        font-size: 12px;
        color: #6B7A90;
    }}

    .panel {{
        background: white;
        border: 1px solid #E3E9F0;
        border-radius: 16px;
        padding: 18px;
        box-shadow: 0 1px 6px rgba(0,0,0,0.04);
        margin-bottom: 16px;
    }}

    .panel-title {{
        font-size: 15px;
        font-weight: 800;
        color: {PAS_TEXT};
        margin-bottom: 12px;
        text-transform: uppercase;
    }}

    .health-green {{
        color: {PAS_GREEN};
        font-weight: 800;
    }}

    .health-amber {{
        color: {PAS_AMBER};
        font-weight: 800;
    }}

    .health-red {{
        color: {PAS_RED};
        font-weight: 800;
    }}

    div[data-testid="stMetricValue"] {{
        font-size: 26px;
        font-weight: 900;
    }}

    .upload-info {{
        background: #FFF8D8;
        border-left: 5px solid {PAS_YELLOW};
        padding: 14px 16px;
        border-radius: 10px;
        margin-bottom: 15px;
        color: #1A1A1A;
    }}

    .small-muted {{
        color: #6B7A90;
        font-size: 12px;
    }}

    .success-box {{
        background: #EAF8EE;
        border-left: 5px solid {PAS_GREEN};
        padding: 12px 14px;
        border-radius: 10px;
        margin-bottom: 12px;
    }}

    .warn-box {{
        background: #FFF3E0;
        border-left: 5px solid {PAS_AMBER};
        padding: 12px 14px;
        border-radius: 10px;
        margin-bottom: 12px;
    }}

    .error-box {{
        background: #FDECEC;
        border-left: 5px solid {PAS_RED};
        padding: 12px 14px;
        border-radius: 10px;
        margin-bottom: 12px;
    }}

    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# HELPERS
# =========================================================

def money(value) -> str:
    try:
        value = float(value)
    except Exception:
        value = 0.0

    sign = "-" if value < 0 else ""
    value = abs(value)

    if value >= 1_000_000:
        return f"{sign}£{value/1_000_000:.2f}m"
    if value >= 1_000:
        return f"{sign}£{value/1_000:.1f}k"
    return f"{sign}£{value:,.0f}"


def full_money(value) -> str:
    try:
        value = float(value)
    except Exception:
        value = 0.0
    return f"£{value:,.2f}"


def clean_text(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalise_col(col: str) -> str:
    col = clean_text(col).lower()
    col = re.sub(r"[^a-z0-9]+", "_", col)
    col = re.sub(r"_+", "_", col).strip("_")
    return col


def detect_month_from_sheet(sheet_name: str) -> str:
    return str(sheet_name).strip()


def safe_sum(df: pd.DataFrame, col: str) -> float:
    if df is None or df.empty or col not in df.columns:
        return 0.0
    return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())


def add_health_columns(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = df.copy()
    df["Forecast Profit"] = pd.to_numeric(df.get("Forecast Profit", 0), errors="coerce").fillna(0)
    df["Forecast Revenue"] = pd.to_numeric(df.get("Forecast Revenue", 0), errors="coerce").fillna(0)
    df["Forecast Margin %"] = np.where(
        df["Forecast Revenue"] != 0,
        (df["Forecast Profit"] / df["Forecast Revenue"]) * 100,
        0,
    )

    def health(row):
        profit = row.get("Forecast Profit", 0)
        margin = row.get("Forecast Margin %", 0)
        if profit < 0:
            return "Over Budget"
        if margin < 5:
            return "At Risk"
        return "On Target"

    df["Health"] = df.apply(health, axis=1)
    return df


def parse_management_forecast(uploaded_file) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Parses the PAS forecast workbook currently used by management.

    Expected structure:
    - Month tabs e.g. May 26, June 26
    - Row 1 contains grouped headings
    - Row 2 contains sub-headings
    - Data starts on row 3
    """
    if uploaded_file is None:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    xls = pd.ExcelFile(uploaded_file)
    monthly_rows = []
    cost_rows = []

    for sheet_name in xls.sheet_names:
        if str(sheet_name).strip().lower().startswith("total"):
            continue

        raw = pd.read_excel(xls, sheet_name=sheet_name, header=None)
        if raw.shape[0] < 3 or raw.shape[1] < 5:
            continue

        row1 = raw.iloc[0].ffill()
        row2 = raw.iloc[1]
        data = raw.iloc[2:].copy()

        # First five columns are expected to be PM, Job, Site, Forecast, Valuation
        base_cols = {
            0: "PM",
            1: "Job Number",
            2: "Job Name",
            3: "Forecast Revenue",
            4: "Valuation",
        }

        for idx, data_row in data.iterrows():
            job = clean_text(data_row.iloc[1] if data_row.shape[0] > 1 else "")
            if not job or job.lower() in ["nan", "none"]:
                continue

            job_name = clean_text(data_row.iloc[2]) if data_row.shape[0] > 2 else ""
            pm = clean_text(data_row.iloc[0]) if data_row.shape[0] > 0 else ""
            forecast_revenue = pd.to_numeric(data_row.iloc[3] if data_row.shape[0] > 3 else 0, errors="coerce")
            valuation = pd.to_numeric(data_row.iloc[4] if data_row.shape[0] > 4 else 0, errors="coerce")

            month = detect_month_from_sheet(sheet_name)

            monthly_rows.append({
                "Month": month,
                "PM": pm,
                "Job Number": job,
                "Job Name": job_name,
                "Forecast Revenue": 0 if pd.isna(forecast_revenue) else float(forecast_revenue),
                "Valuation": 0 if pd.isna(valuation) else float(valuation),
            })

            # Cost columns from column 5 onward
            for col_idx in range(5, raw.shape[1]):
                group = clean_text(row1.iloc[col_idx])
                sub = clean_text(row2.iloc[col_idx])

                if not group and not sub:
                    continue

                value = pd.to_numeric(data_row.iloc[col_idx], errors="coerce")
                if pd.isna(value) or float(value) == 0:
                    continue

                category = group if group else sub
                description = sub if sub else group

                cost_rows.append({
                    "Month": month,
                    "Job Number": job,
                    "Job Name": job_name,
                    "Cost Category": category.strip(),
                    "Cost Description": description.strip(),
                    "Cost Value": float(value),
                    "Source": "Management Forecast Workbook",
                })

    monthly = pd.DataFrame(monthly_rows)
    costs = pd.DataFrame(cost_rows)

    if monthly.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    forecast_summary = (
        monthly.groupby(["Job Number", "Job Name", "PM"], dropna=False)
        .agg({
            "Forecast Revenue": "sum",
            "Valuation": "sum",
        })
        .reset_index()
    )

    if costs.empty:
        cost_summary = pd.DataFrame(columns=["Job Number", "Forecast Cost"])
    else:
        cost_summary = (
            costs.groupby("Job Number", dropna=False)["Cost Value"]
            .sum()
            .reset_index()
            .rename(columns={"Cost Value": "Forecast Cost"})
        )

    jobs = forecast_summary.merge(cost_summary, on="Job Number", how="left")
    jobs["Forecast Cost"] = jobs["Forecast Cost"].fillna(0)
    jobs["Forecast Profit"] = jobs["Forecast Revenue"] - jobs["Forecast Cost"]
    jobs["Actual Cost"] = jobs["Forecast Cost"]
    jobs["Actual Profit"] = jobs["Valuation"] - jobs["Actual Cost"]
    jobs["Approved Variations"] = 0.0
    jobs["Contract Value"] = jobs["Forecast Revenue"] + jobs["Approved Variations"]
    jobs = add_health_columns(jobs)

    return jobs, monthly, costs


def parse_generic_cost_upload(uploaded_file, source_name: str, default_category: str) -> pd.DataFrame:
    """
    Generic cost upload parser.

    Looks for likely columns:
    Job / Job Number / Site / Project
    Supplier
    Description
    Cost / Value / Amount / Net
    Date
    """
    if uploaded_file is None:
        return pd.DataFrame()

    try:
        df = pd.read_excel(uploaded_file)
    except Exception:
        return pd.DataFrame()

    if df.empty:
        return pd.DataFrame()

    colmap = {normalise_col(c): c for c in df.columns}

    def pick(*candidates):
        for c in candidates:
            if c in colmap:
                return colmap[c]
        return None

    job_col = pick("job_number", "job", "project", "site", "contract", "contract_number")
    supplier_col = pick("supplier", "vendor", "company")
    desc_col = pick("description", "item_description", "desc", "details")
    cost_col = pick("cost", "value", "amount", "net", "net_amount", "total", "invoice_value")
    date_col = pick("date", "invoice_date", "cost_date", "transaction_date")

    if not job_col or not cost_col:
        return pd.DataFrame()

    out = pd.DataFrame({
        "Month": pd.to_datetime(df[date_col], errors="coerce").dt.strftime("%b %y") if date_col else "",
        "Job Number": df[job_col].astype(str).str.strip(),
        "Job Name": "",
        "Cost Category": default_category,
        "Cost Description": df[desc_col].astype(str).fillna("") if desc_col else "",
        "Supplier": df[supplier_col].astype(str).fillna("") if supplier_col else "",
        "Cost Value": pd.to_numeric(df[cost_col], errors="coerce").fillna(0),
        "Source": source_name,
    })

    out = out[out["Job Number"].notna() & (out["Job Number"].astype(str).str.strip() != "")]
    out = out[out["Cost Value"] != 0]
    return out


def parse_variations(uploaded_file) -> pd.DataFrame:
    if uploaded_file is None:
        return pd.DataFrame(columns=["Job Number", "Variation Ref", "Description", "Value", "Status", "Date Raised", "Date Approved"])

    try:
        df = pd.read_excel(uploaded_file)
    except Exception:
        return pd.DataFrame(columns=["Job Number", "Variation Ref", "Description", "Value", "Status", "Date Raised", "Date Approved"])

    if df.empty:
        return pd.DataFrame(columns=["Job Number", "Variation Ref", "Description", "Value", "Status", "Date Raised", "Date Approved"])

    colmap = {normalise_col(c): c for c in df.columns}

    def pick(*candidates):
        for c in candidates:
            if c in colmap:
                return colmap[c]
        return None

    job_col = pick("job_number", "job", "project", "site")
    ref_col = pick("variation_ref", "ref", "variation_reference", "variation")
    desc_col = pick("description", "details")
    value_col = pick("value", "amount", "variation_value")
    status_col = pick("status", "variation_status")
    raised_col = pick("date_raised", "raised_date")
    approved_col = pick("date_approved", "approved_date")

    if not job_col or not value_col:
        return pd.DataFrame(columns=["Job Number", "Variation Ref", "Description", "Value", "Status", "Date Raised", "Date Approved"])

    out = pd.DataFrame({
        "Job Number": df[job_col].astype(str).str.strip(),
        "Variation Ref": df[ref_col].astype(str).fillna("") if ref_col else "",
        "Description": df[desc_col].astype(str).fillna("") if desc_col else "",
        "Value": pd.to_numeric(df[value_col], errors="coerce").fillna(0),
        "Status": df[status_col].astype(str).fillna("Pending") if status_col else "Pending",
        "Date Raised": df[raised_col] if raised_col else "",
        "Date Approved": df[approved_col] if approved_col else "",
    })

    return out


def build_combined_data(
    forecast_file,
    materials_plant_file,
    vehicles_file,
    commercial_file,
    finance_file,
):
    jobs, monthly, forecast_costs = parse_management_forecast(forecast_file)

    extra_costs = []
    extra_costs.append(parse_generic_cost_upload(materials_plant_file, "Materials & Plant Upload", "Procurement"))
    extra_costs.append(parse_generic_cost_upload(vehicles_file, "Vehicles Upload", "Vehicles & Fuel"))
    extra_costs.append(parse_generic_cost_upload(finance_file, "Finance Upload", "Labour"))

    variations = parse_variations(commercial_file)
    commercial_costs = parse_generic_cost_upload(commercial_file, "Commercial Upload", "Commercial")
    if not commercial_costs.empty:
        extra_costs.append(commercial_costs)

    costs = forecast_costs.copy()
    for c in extra_costs:
        if c is not None and not c.empty:
            costs = pd.concat([costs, c], ignore_index=True)

    if jobs.empty and not costs.empty:
        jobs = (
            costs.groupby("Job Number", dropna=False)["Cost Value"]
            .sum()
            .reset_index()
            .rename(columns={"Cost Value": "Actual Cost"})
        )
        jobs["Job Name"] = ""
        jobs["PM"] = ""
        jobs["Forecast Revenue"] = 0
        jobs["Valuation"] = 0
        jobs["Forecast Cost"] = jobs["Actual Cost"]
        jobs["Forecast Profit"] = jobs["Forecast Revenue"] - jobs["Forecast Cost"]
        jobs["Actual Profit"] = jobs["Valuation"] - jobs["Actual Cost"]
        jobs["Approved Variations"] = 0
        jobs["Contract Value"] = 0
        jobs = add_health_columns(jobs)

    if not variations.empty and not jobs.empty:
        approved = variations[variations["Status"].astype(str).str.lower().str.contains("approved", na=False)]
        approved_summary = approved.groupby("Job Number")["Value"].sum().reset_index().rename(columns={"Value": "Approved Variations"})
        jobs = jobs.drop(columns=["Approved Variations"], errors="ignore").merge(approved_summary, on="Job Number", how="left")
        jobs["Approved Variations"] = jobs["Approved Variations"].fillna(0)
        jobs["Contract Value"] = jobs["Forecast Revenue"] + jobs["Approved Variations"]

    return jobs, monthly, costs, variations


def kpi_card(label: str, value: str, note: str = ""):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_dot(status: str) -> str:
    if status == "On Target":
        return "🟢"
    if status == "At Risk":
        return "🟠"
    return "🔴"


def make_download_excel(jobs, costs, variations):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if jobs is not None and not jobs.empty:
            jobs.to_excel(writer, index=False, sheet_name="Project Summary")
        if costs is not None and not costs.empty:
            costs.to_excel(writer, index=False, sheet_name="Costs")
        if variations is not None and not variations.empty:
            variations.to_excel(writer, index=False, sheet_name="Variations")
    output.seek(0)
    return output


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown(
        """
        <div class="pas-logo">PAS<span>NW</span></div>
        <div class="pas-subtitle">PROJECT CONTROLS</div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        [
            "Company Dashboard",
            "Project Dashboard",
            "Variations Register",
            "Upload Centre",
            "Data Preview",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.caption("PAS Project Controls")
    st.caption("Version 1.0.0 Prototype")


# =========================================================
# SESSION STATE
# =========================================================

if "jobs" not in st.session_state:
    st.session_state.jobs = pd.DataFrame()
if "monthly" not in st.session_state:
    st.session_state.monthly = pd.DataFrame()
if "costs" not in st.session_state:
    st.session_state.costs = pd.DataFrame()
if "variations" not in st.session_state:
    st.session_state.variations = pd.DataFrame()
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = None


# =========================================================
# UPLOAD CENTRE
# =========================================================

def upload_centre():
    st.markdown('<div class="main-title">Upload Centre</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Upload the latest PAS spreadsheets to update the dashboard.</div>', unsafe_allow_html=True)

    st.markdown(
        """
        <div class="upload-info">
        <strong>Version 1 behaviour:</strong> Upload spreadsheets manually, press <strong>Update Dashboard</strong>, then review the company and job dashboards.
        The management forecast workbook is currently the most important upload because it already contains revenue, valuations and forecast cost headings.
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        forecast_file = st.file_uploader("Management Forecast Workbook", type=["xlsx", "xlsm", "xls"], key="forecast_file")
        materials_plant_file = st.file_uploader("Materials & Plant Spreadsheet", type=["xlsx", "xlsm", "xls"], key="materials_plant_file")
        vehicles_file = st.file_uploader("Vehicles Spreadsheet", type=["xlsx", "xlsm", "xls"], key="vehicles_file")

    with c2:
        commercial_file = st.file_uploader("Commercial Spreadsheet", type=["xlsx", "xlsm", "xls"], key="commercial_file")
        finance_file = st.file_uploader("Finance Spreadsheet", type=["xlsx", "xlsm", "xls"], key="finance_file")

    if st.button("Update Dashboard", type="primary", use_container_width=True):
        jobs, monthly, costs, variations = build_combined_data(
            forecast_file,
            materials_plant_file,
            vehicles_file,
            commercial_file,
            finance_file,
        )
        st.session_state.jobs = jobs
        st.session_state.monthly = monthly
        st.session_state.costs = costs
        st.session_state.variations = variations
        st.session_state.last_refresh = datetime.now().strftime("%d/%m/%Y %H:%M")

        if jobs.empty:
            st.markdown('<div class="error-box">No usable project data was found. Check the uploaded spreadsheet format.</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="success-box">Dashboard updated. {len(jobs)} jobs loaded.</div>', unsafe_allow_html=True)

    if st.session_state.last_refresh:
        st.caption(f"Last updated: {st.session_state.last_refresh}")


# =========================================================
# COMPANY DASHBOARD
# =========================================================

def company_dashboard():
    jobs = st.session_state.jobs.copy()
    costs = st.session_state.costs.copy()
    variations = st.session_state.variations.copy()

    st.markdown('<div class="main-title">Company Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Overview of all live projects.</div>', unsafe_allow_html=True)

    if jobs.empty:
        st.info("Upload the management forecast workbook in the Upload Centre to populate this dashboard.")
        return

    total_revenue = safe_sum(jobs, "Forecast Revenue")
    total_cost = safe_sum(jobs, "Forecast Cost")
    total_profit = safe_sum(jobs, "Forecast Profit")
    actual_cost = safe_sum(jobs, "Actual Cost")
    actual_profit = safe_sum(jobs, "Actual Profit")
    approved_vars = safe_sum(jobs, "Approved Variations")

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        kpi_card("Forecast Revenue", money(total_revenue), "All projects")
    with c2:
        kpi_card("Forecast Cost", money(total_cost), "Forecast expenditure")
    with c3:
        kpi_card("Forecast Profit", money(total_profit), "Revenue less forecast cost")
    with c4:
        kpi_card("Actual Cost", money(actual_cost), "To date / uploaded")
    with c5:
        kpi_card("Actual Profit", money(actual_profit), "Valuation less actual cost")
    with c6:
        kpi_card("Approved Variations", money(approved_vars), "Approved only")

    left, mid, right = st.columns([1.1, 1.4, 1.2])

    with left:
        st.markdown('<div class="panel"><div class="panel-title">Project Health</div>', unsafe_allow_html=True)
        health_counts = jobs["Health"].value_counts().reset_index()
        health_counts.columns = ["Health", "Projects"]
        fig = px.pie(
            health_counts,
            names="Health",
            values="Projects",
            hole=0.55,
            color="Health",
            color_discrete_map={
                "On Target": PAS_GREEN,
                "At Risk": PAS_AMBER,
                "Over Budget": PAS_RED,
            },
        )
        fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10), showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with mid:
        st.markdown('<div class="panel"><div class="panel-title">Forecast Profit by Project</div>', unsafe_allow_html=True)
        chart_df = jobs.sort_values("Forecast Profit", ascending=False).head(10)
        fig = px.bar(
            chart_df,
            x="Forecast Profit",
            y="Job Number",
            orientation="h",
            hover_data=["Job Name", "Forecast Revenue", "Forecast Cost"],
        )
        fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel"><div class="panel-title">Cost Breakdown</div>', unsafe_allow_html=True)
        if not costs.empty:
            cost_summary = costs.groupby("Cost Category")["Cost Value"].sum().reset_index().sort_values("Cost Value", ascending=False)
            fig = px.pie(cost_summary, names="Cost Category", values="Cost Value", hole=0.45)
            fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No cost breakdown available.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel"><div class="panel-title">Project Summary</div>', unsafe_allow_html=True)

    display = jobs.copy()
    display["Health"] = display["Health"].apply(lambda x: f"{status_dot(x)} {x}")
    money_cols = ["Contract Value", "Forecast Revenue", "Forecast Cost", "Forecast Profit", "Actual Cost", "Actual Profit", "Approved Variations"]
    for col in money_cols:
        if col in display.columns:
            display[col] = display[col].apply(full_money)

    st.dataframe(
        display[[
            c for c in [
                "Job Number", "Job Name", "PM", "Health", "Contract Value", "Forecast Revenue",
                "Forecast Cost", "Forecast Profit", "Actual Cost", "Actual Profit", "Approved Variations"
            ] if c in display.columns
        ]],
        use_container_width=True,
        hide_index=True,
    )

    excel = make_download_excel(jobs, costs, variations)
    st.download_button(
        "Download Excel Report",
        data=excel,
        file_name=f"PAS_Project_Controls_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# PROJECT DASHBOARD
# =========================================================

def project_dashboard():
    jobs = st.session_state.jobs.copy()
    costs = st.session_state.costs.copy()
    variations = st.session_state.variations.copy()

    st.markdown('<div class="main-title">Project Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Job-specific budget, cost, variation and forecast view.</div>', unsafe_allow_html=True)

    if jobs.empty:
        st.info("Upload data in the Upload Centre first.")
        return

    job_options = jobs["Job Number"].dropna().astype(str).sort_values().tolist()
    selected_job = st.selectbox("Select Job", job_options)

    job = jobs[jobs["Job Number"].astype(str) == str(selected_job)].iloc[0]
    job_costs = costs[costs["Job Number"].astype(str) == str(selected_job)].copy() if not costs.empty else pd.DataFrame()
    job_vars = variations[variations["Job Number"].astype(str) == str(selected_job)].copy() if not variations.empty else pd.DataFrame()

    st.markdown(f"### {selected_job} — {job.get('Job Name', '')}")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card("Contract Value", money(job.get("Contract Value", 0)), "Incl. approved variations")
    with c2:
        kpi_card("Forecast Revenue", money(job.get("Forecast Revenue", 0)), "")
    with c3:
        kpi_card("Forecast Cost", money(job.get("Forecast Cost", 0)), "")
    with c4:
        kpi_card("Forecast Profit", money(job.get("Forecast Profit", 0)), "")
    with c5:
        kpi_card("Health", str(job.get("Health", "")), "Based on forecast profit/margin")

    left, right = st.columns([1.4, 1])

    with left:
        st.markdown('<div class="panel"><div class="panel-title">Budget vs Actual vs Forecast</div>', unsafe_allow_html=True)
        bar_df = pd.DataFrame({
            "Metric": ["Contract Value", "Forecast Revenue", "Forecast Cost", "Actual Cost", "Forecast Profit"],
            "Value": [
                job.get("Contract Value", 0),
                job.get("Forecast Revenue", 0),
                job.get("Forecast Cost", 0),
                job.get("Actual Cost", 0),
                job.get("Forecast Profit", 0),
            ]
        })
        fig = px.bar(bar_df, x="Metric", y="Value", text_auto=".2s")
        fig.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel"><div class="panel-title">Cost Breakdown</div>', unsafe_allow_html=True)
        if not job_costs.empty:
            cost_summary = job_costs.groupby("Cost Category")["Cost Value"].sum().reset_index().sort_values("Cost Value", ascending=False)
            fig = px.pie(cost_summary, names="Cost Category", values="Cost Value", hole=0.45)
            fig.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No costs found for this job.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel"><div class="panel-title">Variations</div>', unsafe_allow_html=True)
    if not job_vars.empty:
        st.dataframe(job_vars, use_container_width=True, hide_index=True)
    else:
        st.caption("No variations loaded for this job yet.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel"><div class="panel-title">Cost Detail</div>', unsafe_allow_html=True)
    if not job_costs.empty:
        st.dataframe(job_costs, use_container_width=True, hide_index=True)
    else:
        st.caption("No cost detail loaded.")
    st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# VARIATIONS REGISTER
# =========================================================

def variations_register():
    st.markdown('<div class="main-title">Variations Register</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Approved variations increase contract value. Pending and rejected variations remain visible but excluded.</div>', unsafe_allow_html=True)

    variations = st.session_state.variations.copy()

    if variations.empty:
        st.info("No variations uploaded yet. Upload the Commercial spreadsheet in the Upload Centre.")
        return

    c1, c2, c3, c4 = st.columns(4)
    pending = variations[variations["Status"].astype(str).str.lower().str.contains("pending", na=False)]["Value"].sum()
    approved = variations[variations["Status"].astype(str).str.lower().str.contains("approved", na=False)]["Value"].sum()
    rejected = variations[variations["Status"].astype(str).str.lower().str.contains("rejected", na=False)]["Value"].sum()
    total = variations["Value"].sum()

    with c1:
        kpi_card("Pending", money(pending), "Visible only")
    with c2:
        kpi_card("Approved", money(approved), "Included in contract value")
    with c3:
        kpi_card("Rejected", money(rejected), "Excluded")
    with c4:
        kpi_card("Total", money(total), "All variations")

    st.dataframe(variations, use_container_width=True, hide_index=True)


# =========================================================
# DATA PREVIEW
# =========================================================

def data_preview():
    st.markdown('<div class="main-title">Data Preview</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Review what has been imported into the current dashboard session.</div>', unsafe_allow_html=True)

    tabs = st.tabs(["Jobs", "Monthly", "Costs", "Variations"])

    with tabs[0]:
        st.dataframe(st.session_state.jobs, use_container_width=True, hide_index=True)
    with tabs[1]:
        st.dataframe(st.session_state.monthly, use_container_width=True, hide_index=True)
    with tabs[2]:
        st.dataframe(st.session_state.costs, use_container_width=True, hide_index=True)
    with tabs[3]:
        st.dataframe(st.session_state.variations, use_container_width=True, hide_index=True)


# =========================================================
# ROUTER
# =========================================================

if page == "Company Dashboard":
    company_dashboard()
elif page == "Project Dashboard":
    project_dashboard()
elif page == "Variations Register":
    variations_register()
elif page == "Upload Centre":
    upload_centre()
elif page == "Data Preview":
    data_preview()
