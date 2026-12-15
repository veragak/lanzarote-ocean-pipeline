"""Dashboard: the sea and weather in Lanzarote, from the data exported daily by the pipeline.

Run it with:  streamlit run dashboard/app.py
"""

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Lanzarote ocean", page_icon="🌊", layout="wide")


# ---------------------------------------------------------------------------
# Data: every day the pipeline exports the tables the dashboard needs from BigQuery
# to small CSV files (src/export_dashboard_data.py) and publishes them on the
# dashboard-data branch of the repo. The dashboard reads them from there, so it
# needs no keys or passwords. If they can't be reached (no internet), it uses the
# local copy in dashboard/data/, if there is one.
# st.cache_data keeps each file in memory for 1 hour.
# ---------------------------------------------------------------------------
DATA_URL = "https://raw.githubusercontent.com/veragak/lanzarote-ocean-pipeline/dashboard-data/"
LOCAL_FOLDER = Path(__file__).parent / "data"


@st.cache_data(ttl=3600)
def load_csv(name):
    try:
        return pd.read_csv(f"{DATA_URL}{name}.csv")
    except Exception:
        return pd.read_csv(LOCAL_FOLDER / f"{name}.csv")


daily = load_csv("daily")
daily["time"] = pd.to_datetime(daily["time"])

noaa = load_csv("noaa_monthly")
noaa["month"] = pd.to_datetime(noaa["month"])

yearly = load_csv("yearly_sea_temp")
forecast = load_csv("forecast_next_month")

# Readable names for the columns of the daily table (shown in the filters)
VARIABLES = {
    "Sea temperature (°C)": "sea_temp_mean",
    "Air temperature (°C)": "temperature_2m_mean",
    "Highest wave (m)": "wave_height_max",
    "Wave period (s)": "wave_period_max",
    "Strongest wind (km/h)": "wind_speed_10m_max",
    "Strongest gust (km/h)": "wind_gusts_10m_max",
    "Solar radiation (MJ/m²)": "shortwave_radiation_sum",
}


def line_chart(data, x, y, y_title, date_format="%b %Y"):
    """An interactive line chart over time whose vertical axis fits the data (it doesn't start at 0).

    date_format sets how the dates are written under the chart: "%b %Y" = "Jan 2023".
    """
    chart = alt.Chart(data).mark_line().encode(
        x=alt.X(f"{x}:T", title=None, axis=alt.Axis(format=date_format)),
        y=alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip(f"{x}:T", title="Date", format="%d %b %Y"),
                 alt.Tooltip(f"{y}:Q", title=y_title, format=".2f")],
    )
    st.altair_chart(chart, width="stretch")


SECTORS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
WIND_COLUMNS = ["wind_speed_10m_max", "wind_gusts_10m_max"]
WAVE_COLUMNS = ["wave_height_max", "wave_period_max"]


def to_compass(directions):
    """Turn degrees (0–360) into the 8 compass directions: 0° = N, 45° = NE, 90° = E..."""
    return ((directions + 22.5) % 360 // 45).astype(int).map(dict(enumerate(SECTORS)))


def direction_chart(days):
    """Share of days the wind and the waves came from each direction, side by side."""
    shares = pd.DataFrame({
        "Wind": to_compass(days["wind_direction_10m_dominant"].dropna()).value_counts(normalize=True),
        "Waves": to_compass(days["wave_direction_dominant"].dropna()).value_counts(normalize=True),
    }).reindex(SECTORS).fillna(0).rename_axis("direction").reset_index()
    long = shares.melt(id_vars="direction", var_name="what", value_name="share")
    chart = alt.Chart(long).mark_bar().encode(
        x=alt.X("direction:N", sort=SECTORS, title="Comes from"),
        xOffset=alt.XOffset("what:N", sort=["Wind", "Waves"]),
        y=alt.Y("share:Q", title="Share of days", axis=alt.Axis(format="%")),
        color=alt.Color("what:N", title=None, sort=["Wind", "Waves"],
                        scale=alt.Scale(domain=["Wind", "Waves"], range=["#1f4e79", "#9dc3e6"])),
        tooltip=["what", "direction", alt.Tooltip("share:Q", title="Share of days", format=".0%")],
    )
    st.altair_chart(chart, width="stretch")
    diff = (days["wave_direction_dominant"] - days["wind_direction_10m_dominant"]).abs()
    diff = diff.where(diff <= 180, 360 - diff)
    st.caption(f"Directions are where the wind and waves come FROM. In this period, on {(diff <= 45).mean():.0%} "
               "of days the waves came from almost the same direction as the wind (within 45°): they are mostly "
               "made by the local wind, the north-east trade winds (alisios).")


# ---------------------------------------------------------------------------
# Sidebar and title
# ---------------------------------------------------------------------------
st.sidebar.title("🌊 Lanzarote ocean")
st.sidebar.write(
    "Puerto del Carmen, Lanzarote. Updated every day by an automated data pipeline: "
    "Open-Meteo and NOAA → Google BigQuery → dbt, run by GitHub Actions."
)
st.sidebar.markdown("[Code and notebooks on GitHub](https://github.com/veragak/lanzarote-ocean-pipeline)")

# Where the data is measured: Puerto del Carmen, on the south-east coast of Lanzarote
st.sidebar.map(pd.DataFrame({"lat": [28.9231], "lon": [-13.6658]}), zoom=8, size=800, color="#ff7f0e")
st.sidebar.caption("The orange dot is Puerto del Carmen, where the data is measured.")

st.sidebar.subheader("Data last updated")
st.sidebar.write(f"Daily data: {daily['time'].max():%d %B %Y}")
st.sidebar.write(f"NOAA monthly data: {noaa['month'].max():%B %Y}")
st.sidebar.write(f"Forecasts trained on: {pd.Timestamp(forecast['trained_until'].iloc[0]):%B %Y}")

st.title("🌊 The Sea and Weather in Lanzarote")
st.write("Sea temperature, waves and wind in Puerto del Carmen: today, through the year, over 44 years, and next month.")

tab_today, tab_explore, tab_seasons, tab_warming, tab_forecast, tab_about = st.tabs(
    ["🌊 Today", "🔍 Explore", "🗓️ Seasons", "📈 44 years", "🔮 Forecasts", "ℹ️ About"]
)

# ---------------------------------------------------------------------------
# Tab 1: today
# ---------------------------------------------------------------------------
with tab_today:
    latest = daily.iloc[-1]
    previous = daily.iloc[-2]
    st.header(f"The sea on {latest['time']:%A %d %B %Y}")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sea temperature", f"{latest['sea_temp_mean']:.1f} °C",
                f"{latest['sea_temp_mean'] - previous['sea_temp_mean']:+.1f} °C")
    col2.metric("Highest wave", f"{latest['wave_height_max']:.1f} m",
                f"{latest['wave_height_max'] - previous['wave_height_max']:+.1f} m")
    col3.metric("Strongest wind", f"{latest['wind_speed_10m_max']:.0f} km/h",
                f"{latest['wind_speed_10m_max'] - previous['wind_speed_10m_max']:+.0f} km/h")
    col4.metric("Air temperature", f"{latest['temperature_2m_mean']:.1f} °C",
                f"{latest['temperature_2m_mean'] - previous['temperature_2m_mean']:+.1f} °C")
    wind_from = to_compass(pd.Series([latest["wind_direction_10m_dominant"]])).iloc[0]
    waves_from = to_compass(pd.Series([latest["wave_direction_dominant"]])).iloc[0]
    st.write(f"🧭 Wind from the **{wind_from}** · waves from the **{waves_from}**")
    st.caption(f"The small numbers and arrows compare with the day before ({previous['time']:%d %B}). "
               "The latest day is usually yesterday: the weather archive publishes each day a few hours late.")

    st.subheader("Sea temperature, last 30 days")
    last_30 = daily[daily["time"] > daily["time"].max() - pd.Timedelta(days=30)]
    line_chart(last_30, "time", "sea_temp_mean", "Sea temperature (°C)", date_format="%d %b")
    st.download_button("⬇️ Download the last 30 days (CSV)", last_30.to_csv(index=False),
                       file_name="lanzarote_last_30_days.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Tab 2: explore any variable over any period
# ---------------------------------------------------------------------------
with tab_explore:
    st.header("Explore the daily data")

    col_a, col_b, col_c = st.columns(3)
    variable_name = col_a.selectbox("Variable", list(VARIABLES.keys()))
    column = VARIABLES[variable_name]
    dates = col_b.date_input(
        "Period",
        value=(daily["time"].max() - pd.Timedelta(days=365), daily["time"].max()),
        min_value=daily["time"].min(),
        max_value=daily["time"].max(),
    )
    step = col_c.radio("Show", ["Daily", "Weekly average", "Monthly average"], horizontal=True)

    if len(dates) != 2:
        st.info("Choose a start date and an end date.")
    else:
        start, end = pd.to_datetime(dates[0]), pd.to_datetime(dates[1])
        period = daily[(daily["time"] >= start) & (daily["time"] <= end)].set_index("time")[[column]]
        if step == "Weekly average":
            period = period.resample("W").mean()
        elif step == "Monthly average":
            period = period.resample("MS").mean()
        period = period.reset_index()

        m1, m2, m3 = st.columns(3)
        m1.metric("Average", f"{period[column].mean():.2f}")
        m2.metric("Lowest", f"{period[column].min():.2f}")
        m3.metric("Highest", f"{period[column].max():.2f}")
        line_chart(period, "time", column, variable_name)
        st.caption("Source: Open-Meteo Marine and Historical Weather APIs, loaded daily into BigQuery.")
        st.download_button("⬇️ Download this data (CSV)", period.to_csv(index=False),
                           file_name=f"lanzarote_{column}_{dates[0]}_{dates[1]}.csv", mime="text/csv")

        if column in WIND_COLUMNS + WAVE_COLUMNS:
            st.subheader("Where did the wind and the waves come from?")
            days_in_period = daily[(daily["time"] >= start) & (daily["time"] <= end)]
            direction_chart(days_in_period)

# ---------------------------------------------------------------------------
# Tab 3: seasons, comparing years month by month
# ---------------------------------------------------------------------------
with tab_seasons:
    st.header("The sea through the year")
    st.write("One line per year: compare the same month across years.")

    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    # 2022 is left out: the data starts on 23 November 2022, so it has barely one month
    by_month = daily[daily["time"].dt.year >= 2023].copy()
    by_month["year"] = by_month["time"].dt.year.astype(str)
    by_month["month"] = by_month["time"].dt.strftime("%b")

    col_a, col_b = st.columns([1, 2])
    season_name = col_a.selectbox("Variable ", list(VARIABLES.keys()))
    season_column = VARIABLES[season_name]
    all_years = sorted(by_month["year"].unique())
    chosen_years = col_b.multiselect("Years", all_years, default=all_years)

    monthly = (by_month[by_month["year"].isin(chosen_years)]
               .groupby(["year", "month"], as_index=False)[season_column].mean())
    chart = alt.Chart(monthly).mark_line(point=True).encode(
        x=alt.X("month:O", sort=month_order, title=None),
        y=alt.Y(f"{season_column}:Q", title=season_name, scale=alt.Scale(zero=False)),
        color=alt.Color("year:N", title="Year"),
        tooltip=["year", "month", alt.Tooltip(f"{season_column}:Q", format=".2f")],
    )
    st.altair_chart(chart, width="stretch")
    st.caption("Monthly averages of the daily data, from 2023 (the data starts on 23 November 2022, "
               "too little for a line). The current year is not complete yet, so its last month may be partial.")
    st.download_button("⬇️ Download this data (CSV)", monthly.to_csv(index=False),
                       file_name=f"lanzarote_{season_column}_by_month.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Tab 4: 44 years of warming (NOAA)
# ---------------------------------------------------------------------------
with tab_warming:
    st.header("44 years of warming")

    first, last = int(yearly["year"].min()), int(yearly["year"].max())
    years = st.slider("Years", first, last, (first, last))
    chosen = yearly[(yearly["year"] >= years[0]) & (yearly["year"] <= years[1])].copy()

    if len(chosen) < 3:
        st.info("Choose at least 3 years to calculate a trend.")
    else:
        slope, intercept = np.polyfit(chosen["year"], chosen["avg_sst"], 1)
        chosen["trend"] = slope * chosen["year"] + intercept
        warmest = chosen.loc[chosen["avg_sst"].idxmax()]

        m1, m2, m3 = st.columns(3)
        m1.metric("Warming trend", f"{slope * 10:+.2f} °C per decade")
        m2.metric("Change over the period", f"{slope * (years[1] - years[0]):+.1f} °C")
        m3.metric("Warmest year", f"{int(warmest['year'])}", f"{warmest['avg_sst']:.2f} °C", delta_color="off")

        show_extremes = st.checkbox("Also show the warmest and coldest month of each year")
        long = chosen.melt(id_vars="year",
                           value_vars=["avg_sst", "trend"] + (["warmest_month_sst", "coldest_month_sst"] if show_extremes else []),
                           var_name="series", value_name="sst")
        long["series"] = long["series"].replace({
            "avg_sst": "Year average", "trend": "Trend",
            "warmest_month_sst": "Warmest month", "coldest_month_sst": "Coldest month",
        })
        chart = alt.Chart(long).mark_line(point=True).encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("sst:Q", title="Sea temperature (°C)", scale=alt.Scale(zero=False)),
            color=alt.Color("series:N", title=None),
            strokeDash=alt.condition(alt.datum.series == "Trend", alt.value([6, 4]), alt.value([1, 0])),
            tooltip=["year", "series", alt.Tooltip("sst:Q", format=".2f")],
        )
        st.altair_chart(chart, width="stretch")
        st.caption("NOAA OISST monthly data for the 25 km grid cell next to Puerto del Carmen, complete years only "
                   "The trend is a straight line: it shows how much, not why.")
        st.download_button("⬇️ Download the yearly data (CSV)", chosen.to_csv(index=False),
                           file_name="lanzarote_sea_temperature_per_year.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Tab: forecasts (tomorrow, next month, next 12 months), all written to BigQuery by the pipeline
# ---------------------------------------------------------------------------
def forecast_chart(observed, x, y, forecast_x, forecast_y, y_title, date_format):
    """Observed values as a solid line, and a dashed orange segment from the last observed value to the forecast."""
    last = observed.iloc[-1]
    future = pd.DataFrame({x: [last[x], forecast_x], y: [last[y], forecast_y]})
    axis_x = alt.X(f"{x}:T", title=None, axis=alt.Axis(format=date_format))
    axis_y = alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(zero=False))
    observed_line = alt.Chart(observed).mark_line(point=True, color="#1f77b4").encode(
        x=axis_x, y=axis_y,
        tooltip=[alt.Tooltip(f"{x}:T", title="Date", format="%d %b %Y"), alt.Tooltip(f"{y}:Q", title="Observed", format=".2f")])
    forecast_line = alt.Chart(future).mark_line(point=True, color="#ff7f0e", strokeDash=[6, 4]).encode(
        x=axis_x, y=axis_y,
        tooltip=[alt.Tooltip(f"{x}:T", title="Date", format="%d %b %Y"), alt.Tooltip(f"{y}:Q", title="Forecast", format=".2f")])
    st.altair_chart(observed_line + forecast_line, width="stretch")


with tab_forecast:
    st.header("Tomorrow")
    tomorrow_table = load_csv("forecast_tomorrow")
    tomorrow = {"date": pd.Timestamp(tomorrow_table["date"].iloc[0]),
                "sst": tomorrow_table["predicted_sst"].iloc[0],
                "wave": tomorrow_table["predicted_wave"].iloc[0]}
    today_row = daily.iloc[-1]
    last_14 = daily[daily["time"] > daily["time"].max() - pd.Timedelta(days=14)]

    t1, t2 = st.columns(2)
    t1.metric(f"Sea temperature, {tomorrow['date']:%A %d %B}", f"{tomorrow['sst']:.1f} °C",
              f"{tomorrow['sst'] - today_row['sea_temp_mean']:+.2f} °C vs today")
    with t1:
        forecast_chart(last_14, "time", "sea_temp_mean", tomorrow["date"], tomorrow["sst"],
                       "Sea temperature (°C)", "%d %b")
    t2.metric(f"Highest wave, {tomorrow['date']:%A %d %B}", f"{tomorrow['wave']:.1f} m",
              f"{tomorrow['wave'] - today_row['wave_height_max']:+.1f} m vs today")
    with t2:
        forecast_chart(last_14, "time", "wave_height_max", tomorrow["date"], tomorrow["wave"],
                       "Highest wave (m)", "%d %b")
    st.caption("Blue: the last 14 days. Orange, dashed: the forecast for tomorrow, made only from today's sea, waves, "
               "wind and air temperature. On average it is off by about 0.08 °C and 0.17 m, around 11% and 15% better "
               "than assuming tomorrow will be like today. Weather services forecast tomorrow better, with models of "
               "the whole ocean and atmosphere.")

    st.divider()
    st.header("Next month")

    prediction = forecast.iloc[0]
    target_month = pd.Timestamp(prediction["month"])
    same_month_last_year = noaa[noaa["month"] == target_month - pd.DateOffset(years=1)]["sst"]

    m1, m2 = st.columns(2)
    if len(same_month_last_year) == 1:
        m1.metric(f"Predicted sea temperature, {target_month:%B %Y}", f"{prediction['predicted_sst']:.1f} °C",
                  f"{prediction['predicted_sst'] - same_month_last_year.iloc[0]:+.1f} °C vs {target_month.year - 1}")
    else:
        m1.metric(f"Predicted sea temperature, {target_month:%B %Y}", f"{prediction['predicted_sst']:.1f} °C")
    m2.metric("Average error in tests", "0.37 °C",
              help="On average, past forecasts were 0.37 °C away from the real monthly temperature.")

    last_36 = noaa[noaa["month"] > noaa["month"].max() - pd.DateOffset(months=36)]
    forecast_chart(last_36, "month", "sst", target_month, prediction["predicted_sst"],
                   "Sea temperature (°C)", "%b %Y")
    st.caption("Blue: the monthly average sea temperature of the last 3 years (NOAA satellite data). "
               "Orange, dashed: the forecast for next month, from a model that uses the last month, the same month "
               "a year earlier, the time of year and the warming trend. It is retrained automatically every month.")


# ---------------------------------------------------------------------------
# Next 12 months: written to BigQuery every month by src/forecast.py (SARIMA + drift)
# ---------------------------------------------------------------------------
with tab_forecast:
    st.divider()
    st.header("Next 12 months")
    year_ahead = load_csv("forecast_12_months")
    year_ahead["month"] = pd.to_datetime(year_ahead["month"])
    year_ahead = year_ahead.rename(columns={"predicted_sst": "sst"})

    observed = noaa[noaa["month"] > noaa["month"].max() - pd.DateOffset(months=36)]
    axis_x = alt.X("month:T", title=None, axis=alt.Axis(format="%b %Y"))
    axis_y = alt.Y("sst:Q", title="Sea temperature (°C)", scale=alt.Scale(zero=False))

    band = alt.Chart(year_ahead).mark_area(opacity=0.25, color="#ff7f0e").encode(
        x=axis_x, y=alt.Y("low:Q", scale=alt.Scale(zero=False)), y2="high:Q")
    observed_line = alt.Chart(observed).mark_line(point=True, color="#1f77b4").encode(
        x=axis_x, y=axis_y,
        tooltip=[alt.Tooltip("month:T", title="Month", format="%B %Y"), alt.Tooltip("sst:Q", title="Observed", format=".2f")])
    forecast_line = alt.Chart(year_ahead).mark_line(point=True, color="#ff7f0e", strokeDash=[6, 4]).encode(
        x=axis_x, y=axis_y,
        tooltip=[alt.Tooltip("month:T", title="Month", format="%B %Y"),
                 alt.Tooltip("sst:Q", title="Forecast", format=".2f"),
                 alt.Tooltip("low:Q", title="From", format=".2f"),
                 alt.Tooltip("high:Q", title="To", format=".2f")])
    st.altair_chart(band + observed_line + forecast_line, width="stretch")

    warmest = year_ahead.loc[year_ahead["sst"].idxmax()]
    coldest = year_ahead.loc[year_ahead["sst"].idxmin()]
    y1, y2 = st.columns(2)
    y1.metric("Warmest month expected", f"{warmest['month']:%B %Y}", f"{warmest['sst']:.1f} °C", delta_color="off")
    y2.metric("Coldest month expected", f"{coldest['month']:%B %Y}", f"{coldest['sst']:.1f} °C", delta_color="off")
    st.caption("Orange, dashed: the forecast for each of the next 12 months. Shaded: the range where the real value "
               "fell about 8 times out of 10 in tests. Tested on 59 past forecasts (2021–2025), the average error grows "
               "the further ahead it looks: 0.4 °C one month ahead, 0.6 °C six months and a year ahead, against 0.8 °C "
               "for simply \"same as the same month last year\". A year ahead, the model knows what that month is usually "
               "like and that the sea keeps warming, not whether it will be an unusual year like 2023. "
               "Model: SARIMA with a warming drift, a classic time-series model, retrained every month.")
    st.download_button("⬇️ Download the 12-month forecast (CSV)", year_ahead.to_csv(index=False),
                       file_name="lanzarote_sea_temperature_forecast_12_months.csv", mime="text/csv")


# ---------------------------------------------------------------------------
# Tab: wind and waves (compass roses)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Tab: about the project
# ---------------------------------------------------------------------------
with tab_about:
    st.header("About this project")
    st.write("An end-to-end data project about the sea around Lanzarote, the island where I grew up: "
             "a cloud data pipeline, an analysis of 44 years of warming, and forecasts, all updated automatically.")

    st.subheader("How the data gets here")
    st.graphviz_chart("""
        digraph {
            rankdir=LR; nodesep=0.4; ranksep=0.5;
            node [shape=box, style="rounded,filled", fillcolor="#e8f1fa", fontname="Helvetica", fontsize=11];
            edge [color="#555555", arrowsize=0.7];
            api [label="Open-Meteo\\n(daily sea, waves,\\nweather)"];
            noaa [label="NOAA satellites\\n(monthly sea temperature\\nsince 1981)"];
            py [label="Python\\ndownload and clean"];
            bq [label="Google BigQuery\\n(data warehouse)", fillcolor="#fde9d9"];
            dbt [label="dbt\\nsummary tables\\n+ 16 data tests"];
            ml [label="Forecast models\\n(tomorrow: daily\\nnext month, 12 months: monthly)"];
            export [label="Daily export\\n(small public files)"];
            app [label="This dashboard", fillcolor="#e2f0d9"];
            api -> py; noaa -> py; py -> bq; bq -> dbt; bq -> ml; dbt -> export; ml -> export; export -> app;
        }
    """)
    st.caption("All tables, including the ones built by dbt and the forecasts, are stored in Google BigQuery. "
               "Every day the tables this dashboard needs are exported to small files, which it reads.")
    st.markdown("""
**Step by step, every day (automatically):**

1. **Collect.** Early every morning, GitHub Actions starts a free computer in the cloud. It downloads the latest
   sea temperature, waves and weather for Puerto del Carmen from Open-Meteo, and the monthly sea temperature
   measured by NOAA's satellites since 1981.
2. **Clean.** Python turns the hourly sea temperature into one value per day, checks for missing data, and joins
   sea, waves and weather into one table with one row per day.
3. **Store.** The tables are loaded into Google BigQuery, a data warehouse in the cloud, where they stay
   between runs.
4. **Summarise and check.** dbt runs SQL inside BigQuery to build summary tables (per month and per year), then
   runs 16 data tests, for example \"exactly one row per day\" and \"no missing averages\". If something is wrong,
   the run fails and nothing broken reaches the dashboard.
5. **Forecast.** A model predicts tomorrow's sea temperature and waves, and saves the result in BigQuery.
6. **Export and show.** The tables this dashboard needs are saved as small files (the data is public:
   sea, waves and weather), and the dashboard turns them into the charts you see. This way it needs no
   passwords or keys to reach the data warehouse.

**Once a month** (day 10), a second run retrains the models that forecast next month and the next 12 months.
""")

    st.subheader("Data sources")
    st.markdown(
        "- **Open-Meteo** Marine and Historical Weather APIs: daily sea temperature, waves and weather at "
        "Puerto del Carmen, from November 2022.\n"
        "- **NOAA OISST v2 High Resolution**: monthly sea temperature from satellites, buoys and ships since 1981, "
        "for the 25 km grid cell next to Puerto del Carmen. Data provided by the NOAA PSL, Boulder, Colorado, USA, "
        "from their website at https://psl.noaa.gov"
    )

    st.subheader("Forecast models and how accurate they are")
    st.table(pd.DataFrame({
        "Forecast": ["Tomorrow: sea temperature", "Tomorrow: highest wave", "Next month",
                     "Next 12 months", "Next 12 months"],
        "Model": ["Linear regression", "Random forest", "Linear regression (month as a circle + trend)",
                  "SARIMA + warming drift", "SARIMA + warming drift"],
        "Average error in tests": ["0.08 °C", "0.17 m", "0.37 °C", "0.4 °C one month ahead", "0.6 °C a year ahead"],
        "Simple rule for comparison": ["0.09 °C (tomorrow = today)", "0.20 m (tomorrow = today)",
                                       "0.75 °C (same month last year)", "0.75 °C", "0.79 °C"],
    }).set_index("Forecast"))

    st.subheader("Tools")
    st.write("Python (pandas, scikit-learn, statsmodels, xarray), SQL, Google BigQuery, dbt, GitHub Actions, "
             "Google Cloud IAM (Workload Identity Federation), Streamlit, Altair.")
    st.markdown("Built by Vera Gak Anagrova · [GitHub repository](https://github.com/veragak/lanzarote-ocean-pipeline) "
                "· [veragak.github.io](https://veragak.github.io)")
