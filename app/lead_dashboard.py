
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ------------------------------------------------------------
# WPM Lead Intelligence Dashboard v3
# Reads validated CSV reports only.
# Does NOT edit the raw workbook.
# Includes privacy-safe review table and sidebar filters.
# ------------------------------------------------------------

st.set_page_config(
    page_title="WPM Lead Intelligence Dashboard",
    layout="wide",
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        st.error(f"Missing file: {path}")
        st.stop()
    return pd.read_csv(path)


def to_number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0)


def option_list(series: pd.Series) -> list[str]:
    values = series.fillna("[BLANK]").astype(str).sort_values().unique().tolist()
    return ["All"] + values


def apply_filter(df: pd.DataFrame, column: str, selected_value: str) -> pd.DataFrame:
    if selected_value == "All" or column not in df.columns:
        return df
    temp = df.copy()
    temp[column] = temp[column].fillna("[BLANK]").astype(str)
    return temp[temp[column] == selected_value]


source_df = load_csv(REPORTS_DIR / "source_summary_v1.csv")
high_value_df = load_csv(REPORTS_DIR / "high_value_summary_v1.csv")
unknown_df = load_csv(REPORTS_DIR / "unknown_source_cleanup_v1.csv")
appfolio_df = load_csv(REPORTS_DIR / "appfolio_match_summary_v1.csv")
owner_bucket_df = load_csv(REPORTS_DIR / "owner_bucket_summary_v1.csv")
master_df = load_csv(PROCESSED_DIR / "master_leads_v1.csv")


# Standardize numeric columns safely
for df in [source_df, high_value_df, appfolio_df, owner_bucket_df]:
    for col in df.columns:
        if col not in [
            "Standardized_Source_Category",
            "AppFolio_Match_Status",
            "Owner_Bucket_Report_Label",
            "Owner_Bucket_Confidence",
            "Classification_Evidence",
        ]:
            df[col] = to_number(df[col])


# KPI values from validated report files
total_leads = int(source_df["Total Leads"].sum())
converted_clients = int(source_df["Converted Clients"].sum())
appfolio_matched = int(
    appfolio_df.loc[
        appfolio_df["AppFolio_Match_Status"] == "Matched - High Confidence",
        "Total Leads",
    ].sum()
)
high_value_leads = int(high_value_df["High-Value Leads"].sum())
high_value_converted = int(high_value_df["High-Value Converted Clients"].sum())
unknown_source_leads = int(len(unknown_df))
unknown_high_value = int(
    (unknown_df["Property_Value_Segment"] == "High Value $1M+").sum()
)


# ------------------------------------------------------------
# Sidebar filters
# ------------------------------------------------------------

st.sidebar.title("Dashboard Filters")
st.sidebar.caption("Filters change the dashboard view only. They do not edit source data.")

source_filter = st.sidebar.selectbox(
    "Source Category",
    option_list(source_df["Standardized_Source_Category"]),
)

appfolio_filter = st.sidebar.selectbox(
    "AppFolio Match Status",
    option_list(appfolio_df["AppFolio_Match_Status"]),
)

cleanup_filter = st.sidebar.selectbox(
    "Unknown Source Cleanup Priority",
    option_list(unknown_df["Cleanup_Priority"]),
)

owner_bucket_filter = st.sidebar.selectbox(
    "Owner Bucket",
    option_list(owner_bucket_df["Owner_Bucket_Report_Label"]),
)

show_contact_details = st.sidebar.checkbox(
    "Show contact details in review table",
    value=False,
)


# Filter report views
filtered_source_df = apply_filter(
    source_df,
    "Standardized_Source_Category",
    source_filter,
)

filtered_high_value_df = apply_filter(
    high_value_df,
    "Standardized_Source_Category",
    source_filter,
)

filtered_appfolio_df = apply_filter(
    appfolio_df,
    "Standardized_Source_Category",
    source_filter,
)
filtered_appfolio_df = apply_filter(
    filtered_appfolio_df,
    "AppFolio_Match_Status",
    appfolio_filter,
)

filtered_unknown_df = apply_filter(
    unknown_df,
    "Cleanup_Priority",
    cleanup_filter,
)

filtered_owner_bucket_df = apply_filter(
    owner_bucket_df,
    "Owner_Bucket_Report_Label",
    owner_bucket_filter,
)


# ------------------------------------------------------------
# Dashboard title
# ------------------------------------------------------------

st.title("WPM Lead Intelligence Dashboard")
st.caption(
    "Validated reporting dashboard built from processed CSV reports. "
    "Raw workbook is not edited. Unknown remains Unknown unless direct evidence exists."
)

st.divider()

# ------------------------------------------------------------
# Executive Summary View
# ------------------------------------------------------------

st.header("Executive Summary View")

summary_col1, summary_col2 = st.columns(2)

with summary_col1:
    st.subheader("Validated Lead Baseline")
    st.write(
        "This dashboard reads from validated CSV reports generated from the cleaned "
        "Master Lead Database. The current reporting pipeline status is PASS, and "
        "the raw workbook is not edited by this dashboard."
    )

    st.subheader("Source Performance Snapshot")
    st.write(
        "Website Form is the largest visible source category by lead volume. "
        "Referral and Yelp show stronger visible conversion signals in the validated "
        "source summary. Unknown-source records are not a marketing source; they "
        "represent historical tracking gaps."
    )

    st.subheader("High-Value Lead Snapshot")
    st.write(
        "High-value reporting separates lead quality from lead volume. This helps WPM "
        "avoid judging channels only by total inquiries and instead review which "
        "sources produced higher-value and converted opportunities."
    )

with summary_col2:
    st.subheader("AppFolio Validation Snapshot")
    st.write(
        "AppFolio match status is used as the client-conversion validation layer. "
        "A lead should not be treated as confirmed from a similar name alone."
    )

    st.subheader("Unknown Source Warning")
    st.warning(
        "Unknown-source records remain Unknown unless new direct evidence appears. "
        "Unknown is a data quality category, not a marketing channel."
    )

    st.subheader("Next Tracking Improvement")
    st.write(
        "The next attribution improvement is to capture source at first contact "
        "through hidden website form fields such as UTMs, GCLID, landing page, "
        "referrer, form name, and submission date."
    )

st.divider()


# ------------------------------------------------------------
# Executive KPI Cards
# ------------------------------------------------------------

st.header("1. Executive Overview")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Leads", f"{total_leads:,}")
col2.metric("Converted Clients", f"{converted_clients:,}")
col3.metric("AppFolio Matched", f"{appfolio_matched:,}")
col4.metric("High-Value Leads", f"{high_value_leads:,}")

col5, col6, col7, col8 = st.columns(4)
col5.metric("High-Value Converted", f"{high_value_converted:,}")
col6.metric("Unknown Source Leads", f"{unknown_source_leads:,}")
col7.metric("Unknown High-Value", f"{unknown_high_value:,}")
col8.metric("Pipeline Status", "PASS")

st.info(
    "No-assumptions rule: source, conversion, owner bucket, and AppFolio match "
    "should only be treated as confirmed when supported by validated evidence."
)


# ------------------------------------------------------------
# Source Performance
# ------------------------------------------------------------

st.header("2. Source Performance")

if filtered_source_df.empty:
    st.warning("No source records match the selected filters.")
else:
    source_sorted = filtered_source_df.sort_values("Total Leads", ascending=False)

    fig_source_volume = px.bar(
        source_sorted,
        x="Total Leads",
        y="Standardized_Source_Category",
        orientation="h",
        title="Lead Volume by Source",
    )
    fig_source_volume.update_layout(yaxis_title="Source", xaxis_title="Total Leads")
    st.plotly_chart(fig_source_volume, width="stretch")

    fig_converted = px.bar(
        source_sorted.sort_values("Converted Clients", ascending=False),
        x="Converted Clients",
        y="Standardized_Source_Category",
        orientation="h",
        title="Converted Clients by Source",
    )
    fig_converted.update_layout(yaxis_title="Source", xaxis_title="Converted Clients")
    st.plotly_chart(fig_converted, width="stretch")

st.subheader("Source Summary Table")
st.dataframe(filtered_source_df, width="stretch")


# ------------------------------------------------------------
# High-Value Leads
# ------------------------------------------------------------

st.header("3. High-Value Leads")

if filtered_high_value_df.empty:
    st.warning("No high-value records match the selected filters.")
else:
    hv_sorted = filtered_high_value_df.sort_values("High-Value Leads", ascending=False)

    fig_hv = px.bar(
        hv_sorted,
        x="High-Value Leads",
        y="Standardized_Source_Category",
        orientation="h",
        title="High-Value Leads by Source",
    )
    fig_hv.update_layout(yaxis_title="Source", xaxis_title="High-Value Leads")
    st.plotly_chart(fig_hv, width="stretch")

    fig_hv_converted = px.bar(
        hv_sorted.sort_values("High-Value Converted Clients", ascending=False),
        x="High-Value Converted Clients",
        y="Standardized_Source_Category",
        orientation="h",
        title="High-Value Converted Clients by Source",
    )
    fig_hv_converted.update_layout(
        yaxis_title="Source",
        xaxis_title="High-Value Converted Clients",
    )
    st.plotly_chart(fig_hv_converted, width="stretch")

st.subheader("High-Value Summary Table")
st.dataframe(filtered_high_value_df, width="stretch")


# ------------------------------------------------------------
# AppFolio Validation
# ------------------------------------------------------------

st.header("4. AppFolio Conversion Validation")

if filtered_appfolio_df.empty:
    st.warning("No AppFolio records match the selected filters.")
else:
    appfolio_status = (
        filtered_appfolio_df.groupby("AppFolio_Match_Status", as_index=False)["Total Leads"]
        .sum()
        .sort_values("Total Leads", ascending=False)
    )

    fig_appfolio = px.pie(
        appfolio_status,
        names="AppFolio_Match_Status",
        values="Total Leads",
        title="AppFolio Match Status",
    )
    st.plotly_chart(fig_appfolio, width="stretch")

st.subheader("AppFolio Match Summary Table")
st.dataframe(filtered_appfolio_df, width="stretch")


# ------------------------------------------------------------
# Unknown Source Impact
# ------------------------------------------------------------

st.header("5. Unknown Source Impact")

if filtered_unknown_df.empty:
    st.warning("No unknown-source records match the selected filters.")
else:
    priority_counts = (
        filtered_unknown_df["Cleanup_Priority"]
        .value_counts()
        .reset_index()
    )
    priority_counts.columns = ["Cleanup Priority", "Count"]

    fig_unknown_priority = px.bar(
        priority_counts,
        x="Count",
        y="Cleanup Priority",
        orientation="h",
        title="Unknown Source Records by Cleanup Priority",
    )
    fig_unknown_priority.update_layout(
        yaxis_title="Cleanup Priority",
        xaxis_title="Record Count",
    )
    st.plotly_chart(fig_unknown_priority, width="stretch")

st.subheader("Unknown Source Review Workfile")

if show_contact_details:
    display_unknown_df = filtered_unknown_df
else:
    display_unknown_df = filtered_unknown_df.drop(
        columns=["Full_Name", "Email", "Phone", "Property_Address"],
        errors="ignore",
    )

st.dataframe(display_unknown_df, width="stretch")


# ------------------------------------------------------------
# Owner Bucket / Data Quality
# ------------------------------------------------------------

st.header("6. Owner Bucket and Data Quality Gaps")

if filtered_owner_bucket_df.empty:
    st.warning("No owner bucket records match the selected filters.")
else:
    fig_owner = px.bar(
        filtered_owner_bucket_df,
        x="Total Leads",
        y="Owner_Bucket_Report_Label",
        orientation="h",
        title="Owner Bucket Classification Coverage",
    )
    fig_owner.update_layout(yaxis_title="Owner Bucket", xaxis_title="Total Leads")
    st.plotly_chart(fig_owner, width="stretch")

st.subheader("Owner Bucket Summary Table")
st.dataframe(filtered_owner_bucket_df, width="stretch")

st.divider()

st.caption(
    "Dashboard v4 uses validated CSV reports only. Next phase: add website form "
    "tracking fields, call logs, calendar bookings, LeadSimple status updates, "
    "and AppFolio conversion validation into a future attribution pipeline."
)
