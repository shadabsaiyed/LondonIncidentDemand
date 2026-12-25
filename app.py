
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"

CATEGORIES = ["False Alarm", "Fire", "Special Service"]

CATEGORY_COLORS = {
    "False Alarm": "#38BDF8",
    "Fire": "#FB923C",
    "Special Service": "#2DD4BF",
}

METHOD_LABELS = {
    "previous_week": "Previous week",
    "four_week_mean": "Four-week mean",
    "seasonal_52": "Seasonal 52",
    "boosted": "Gradient boosting",
}

st.set_page_config(
    page_title="London Incident Demand",
    page_icon="🚒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------
# Dashboard styling
# -----------------------------

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B1120;
        color: #E5E7EB;
    }

    [data-testid="stSidebar"] {
        background-color: #111827;
    }

    [data-testid="stMetric"] {
        background-color: #172033;
        border: 1px solid #263449;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #9CA3AF;
    }

    [data-testid="stMetricValue"] {
        color: #F9FAFB;
    }

    h1, h2, h3 {
        color: #F9FAFB;
    }

    .subtitle {
        color: #9CA3AF;
        font-size: 15px;
    }

    .section-note {
        color: #9CA3AF;
        font-size: 13px;
    }

    div[data-testid="stTabs"] button {
        color: #D1D5DB;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------
# Data loading
# -----------------------------

@st.cache_data
def load_data():
    files = {
        "weekly": "weekly.csv",
        "metrics": "metrics.csv",
        "backtest": "backtest.csv",
        "validation": "validation.csv",
        "forecast": "next_week.csv",
    }

    data = {}

    for key, filename in files.items():
        path = OUT / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Missing file: {path}\n"
                "Run the project pipeline first."
            )

        data[key] = pd.read_csv(path)

    data["weekly"]["week"] = pd.to_datetime(data["weekly"]["week"])
    data["backtest"]["week"] = pd.to_datetime(data["backtest"]["week"])
    data["forecast"]["week"] = pd.to_datetime(data["forecast"]["week"])

    return data


try:
    data = load_data()
except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()

weekly = data["weekly"]
metrics = data["metrics"]
backtest = data["backtest"]
validation = data["validation"]
forecast = data["forecast"]


# -----------------------------
# Header
# -----------------------------

st.title("🚒 London Incident Demand Forecast")

st.markdown(
    """
    <p class="subtitle">
    Exploring historical London Fire Brigade incidents and evaluating
    one-week-ahead forecasting methods.
    </p>
    """,
    unsafe_allow_html=True,
)

st.divider()


# -----------------------------
# Sidebar filters
# -----------------------------

st.sidebar.title("Dashboard Controls")
st.sidebar.caption("Filter the historical incident analysis.")

selected_categories = st.sidebar.multiselect(
    "Incident categories",
    options=CATEGORIES,
    default=CATEGORIES,
)

if not selected_categories:
    st.warning("Select at least one incident category.")
    st.stop()

min_date = weekly["week"].min().date()
max_date = weekly["week"].max().date()

date_range = st.sidebar.date_input(
    "Historical date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered_weekly = weekly[
    (weekly["category"].isin(selected_categories))
    & (weekly["week"].dt.date >= start_date)
    & (weekly["week"].dt.date <= end_date)
].copy()

filtered_backtest = backtest[
    backtest["category"].isin(selected_categories)
].copy()


# -----------------------------
# Overview KPIs
# -----------------------------

overall_boosted = metrics[
    (metrics["segment"] == "All")
    & (metrics["method"] == "boosted")
].iloc[0]

test_weeks = backtest["week"].nunique()

total_categories = weekly["category"].nunique()

st.subheader("Project Overview")

k1, k2, k3, k4 = st.columns(4)

k1.metric("Incident categories", total_categories)
k2.metric("Historical observations", f"{len(weekly):,}")
k3.metric("2023 test weeks", test_weeks)
k4.metric("Gradient boosting MAE", f"{overall_boosted['mae']:.2f}")

st.caption(
    "MAE represents the average absolute prediction error "
    "in incidents per category-week."
)

st.divider()


# -----------------------------
# Tabs
# -----------------------------

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📈 Incident Trends",
        "🎯 Model Performance",
        "🔍 Error Diagnostics",
        "🔮 Historical Forecast",
    ]
)


# -----------------------------
# Tab 1: Incident trends
# -----------------------------

with tab1:
    st.subheader("Weekly Incident Demand")

    st.caption(
        "Historical weekly incident counts. "
        "Use the sidebar to filter categories and dates."
    )

    fig = px.line(
        filtered_weekly,
        x="week",
        y="n",
        color="category",
        color_discrete_map=CATEGORY_COLORS,
        labels={
            "week": "Week",
            "n": "Number of incidents",
            "category": "Incident category",
        },
        template="plotly_dark",
    )

    fig.update_layout(
        height=480,
        hovermode="x unified",
        legend_title_text="Category",
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Category Summary")

    summary = (
        filtered_weekly.groupby("category")["n"]
        .agg(["sum", "mean", "min", "max"])
        .reset_index()
    )

    summary.columns = [
        "Category",
        "Total incidents",
        "Average weekly incidents",
        "Minimum weekly incidents",
        "Maximum weekly incidents",
    ]

    summary["Average weekly incidents"] = (
        summary["Average weekly incidents"].round(1)
    )

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True,
    )


# -----------------------------
# Tab 2: Model performance
# -----------------------------

with tab2:
    st.subheader("2023 Holdout Test Performance")

    st.caption(
        "Comparison of forecasting methods on the final 2023 test period."
    )

    overall_metrics = metrics[metrics["segment"] == "All"].copy()

    overall_metrics["method_label"] = (
        overall_metrics["method"].map(METHOD_LABELS)
    )

    overall_metrics = overall_metrics.sort_values("mae")

    fig = px.bar(
        overall_metrics,
        x="method_label",
        y="mae",
        color="method_label",
        text=overall_metrics["mae"].map(lambda x: f"{x:.2f}"),
        labels={
            "method_label": "Forecasting method",
            "mae": "Mean Absolute Error",
            "method_label": "Forecasting method",
        },
        template="plotly_dark",
        color_discrete_sequence=[
            "#38BDF8",
            "#2DD4BF",
            "#FB923C",
            "#A78BFA",
        ],
    )

    fig.update_layout(
        height=400,
        showlegend=False,
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(fig, use_container_width=True)

    display_metrics = overall_metrics[
        ["method_label", "mae", "rmse", "bias", "wape"]
    ].copy()

    display_metrics.columns = [
        "Method",
        "MAE",
        "RMSE",
        "Bias",
        "WAPE",
    ]

    display_metrics["WAPE"] = (
        display_metrics["WAPE"] * 100
    ).map(lambda x: f"{x:.2f}%")

    for column in ["MAE", "RMSE", "Bias"]:
        display_metrics[column] = display_metrics[column].round(2)

    st.dataframe(
        display_metrics,
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    st.subheader("Performance by Incident Category")

    category_metrics = metrics[
        metrics["segment"].isin(selected_categories)
    ].copy()

    category_metrics["method_label"] = (
        category_metrics["method"].map(METHOD_LABELS)
    )

    fig = px.bar(
        category_metrics,
        x="segment",
        y="mae",
        color="method_label",
        barmode="group",
        labels={
            "segment": "Incident category",
            "mae": "Mean Absolute Error",
            "method_label": "Forecasting method",
        },
        template="plotly_dark",
    )

    fig.update_layout(
        height=450,
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("2022 Validation Results")

    validation_all = validation[
        validation["segment"] == "All"
    ].copy()

    validation_all["Method"] = (
        validation_all["method"].map(METHOD_LABELS)
    )

    validation_all = validation_all[
        ["Method", "mae", "rmse", "bias", "wape"]
    ]

    validation_all.columns = [
        "Method", "MAE", "RMSE", "Bias", "WAPE"
    ]

    validation_all["WAPE"] = (
        validation_all["WAPE"] * 100
    ).map(lambda x: f"{x:.2f}%")

    for column in ["MAE", "RMSE", "Bias"]:
        validation_all[column] = validation_all[column].round(2)

    st.dataframe(
        validation_all,
        use_container_width=True,
        hide_index=True,
    )


# -----------------------------
# Tab 3: Error diagnostics
# -----------------------------

with tab3:
    st.subheader("Actual vs Predicted")

    diagnostic_category = st.selectbox(
        "Select incident category",
        selected_categories,
        key="diagnostic_category",
    )

    category_backtest = backtest[
        backtest["category"] == diagnostic_category
    ].sort_values("week").copy()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=category_backtest["week"],
            y=category_backtest["n"],
            mode="lines",
            name="Actual incidents",
            line=dict(color="#38BDF8", width=2),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=category_backtest["week"],
            y=category_backtest["selected"],
            mode="lines",
            name="Gradient boosting prediction",
            line=dict(color="#FB923C", width=2),
        )
    )

    fig.update_layout(
        template="plotly_dark",
        height=450,
        hovermode="x unified",
        xaxis_title="Week",
        yaxis_title="Number of incidents",
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(fig, use_container_width=True)

    # Positive residual = underprediction.
    # Negative residual = overprediction.
    category_backtest["residual"] = (
        category_backtest["n"] - category_backtest["selected"]
    )

    st.subheader("Residuals Over Time")

    residual_fig = px.scatter(
        category_backtest,
        x="week",
        y="residual",
        color_discrete_sequence=["#A78BFA"],
        labels={
            "week": "Week",
            "residual": "Actual - Predicted",
        },
        template="plotly_dark",
    )

    residual_fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#F87171",
    )

    residual_fig.update_layout(
        height=350,
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(residual_fig, use_container_width=True)

    st.subheader("Residual Distribution")

    hist_fig = px.histogram(
        category_backtest,
        x="residual",
        nbins=20,
        color_discrete_sequence=["#2DD4BF"],
        labels={"residual": "Actual - Predicted"},
        template="plotly_dark",
    )

    hist_fig.update_layout(
        height=350,
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(hist_fig, use_container_width=True)

    avg_residual = category_backtest["residual"].mean()
    category_mae = category_backtest["residual"].abs().mean()

    d1, d2 = st.columns(2)
    d1.metric("Mean residual", f"{avg_residual:.2f}")
    d2.metric("Category MAE", f"{category_mae:.2f}")

    st.caption(
        "Positive residuals indicate underprediction; "
        "negative residuals indicate overprediction."
    )


# -----------------------------
# Tab 4: Historical forecast
# -----------------------------

with tab4:
    st.subheader("Historical Next-Week Forecast")

    forecast_date = forecast["week"].min().strftime("%d %B %Y")

    st.warning(
        f"Historical demonstration forecast for {forecast_date}. "
        "This is not a live forecast."
    )

    forecast_display = forecast[
        forecast["category"].isin(selected_categories)
    ].copy()

    forecast_display["forecast"] = (
        forecast_display["forecast"].round(0).astype(int)
    )

    forecast_display.columns = [
        "Week",
        "Incident category",
        "Forecast incidents",
    ]

    st.dataframe(
        forecast_display,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Forecast by Category")

    fig = px.bar(
        forecast_display,
        x="Incident category",
        y="Forecast incidents",
        color="Incident category",
        color_discrete_map=CATEGORY_COLORS,
        text="Forecast incidents",
        template="plotly_dark",
    )

    fig.update_layout(
        height=400,
        showlegend=False,
        plot_bgcolor="#111827",
        paper_bgcolor="#0B1120",
    )

    st.plotly_chart(fig, use_container_width=True)


# -----------------------------
# Footer
# -----------------------------

st.divider()

st.markdown(
    """
    <p class="section-note">
    Data source: London Fire Brigade incident records via London Datastore.
    Historical dataset: January 2018 – December 2023.
    Forecast evaluation: chronological 2023 holdout period.
    </p>
    """,
    unsafe_allow_html=True,
)
