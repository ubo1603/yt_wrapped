# app.py - the streamlit dashboard
# streamlit reruns the whole file every time the user clicks something
# so api results have to go in session_state or they get lost

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from p1_parser import load_watch_history, load_search_history
from p3_youtube_api import fetch_categories, add_categories
from p4_analysis import (
    summary_stats,
    monthly_activity,
    heatmap_data,
    top_channels,
    category_distribution,
    category_over_time,
    detect_sessions,
    session_stats,
    session_summary,
    session_length_distribution,
    watch_streaks,
    time_of_day,
    watch_time_stats,
    search_summary_stats,
    top_queries,
    top_query_words,
    search_monthly_activity,
    search_heatmap_data,
)

st.set_page_config(
    page_title="YouTube Wrapped",
    page_icon="▶",
    layout="wide"
)

WATCH_LOCAL  = "history/watch-history.json"
SEARCH_LOCAL = "history/search-history.json"


# sidebar

with st.sidebar:
    st.title("▶ YouTube Wrapped")

    if os.path.exists(WATCH_LOCAL):
        st.success("watch-history.json found in history/")
        watch_file = WATCH_LOCAL
    else:
        st.write("Watch history")
        watch_file = st.file_uploader("Upload watch-history.json", type=["json"])

    if os.path.exists(SEARCH_LOCAL):
        st.success("search-history.json found in history/")
        search_file = SEARCH_LOCAL
    else:
        st.write("Search history (optional)")
        search_file = st.file_uploader("Upload search-history.json", type=["json"])

    st.divider()

    st.write("YouTube API key (optional)")
    api_key = st.text_input("API key", type="password")

    if st.session_state.get("api_categories"):
        st.caption("API categories active")
        if st.button("Clear API data"):
            st.session_state["api_categories"] = {}
            st.session_state["api_key_used"] = ""
            st.rerun()
    elif api_key:
        if st.button("Enable API for better analytics"):
            st.session_state["fetch_requested"] = True

    with st.expander("How to get an API key"):
        st.markdown("""
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use an existing one)
3. Go to **APIs & Services → Library**
4. Search for **YouTube Data API v3** and enable it
5. Go to **APIs & Services → Credentials**
6. Click **Create credentials → API key**
7. Copy the key and paste it above

The free quota is 10,000 units per day.
Each video lookup costs 1 unit, so you can fetch
up to 10,000 videos per day for free.
""")

    st.divider()

    # shorts filter only works with api data (need duration)
    has_api_data = bool(st.session_state.get("api_categories"))

    if has_api_data:
        exclude_shorts = st.checkbox("Exclude YouTube Shorts")
    else:
        exclude_shorts = st.checkbox("Exclude YouTube Shorts", disabled=True)
        st.caption("API data is needed for this")
        exclude_shorts = False

    st.divider()
    st.caption("Data stays local")


# landing page if no file yet

if watch_file is None:
    st.title("YouTube Wrapped")
    st.write("Upload your watch-history.json file to start, or place it in a `history/` folder next to this script.")

    st.markdown("""
### How to get the files

1. Go to Google Takeout
2. Deselect everything
3. Select **YouTube and YouTube Music**
4. Choose only **History**
5. Download the export
6. Open the `history` folder

You should find:

- `watch-history.json`
- `search-history.json`

**Option A** — place these files in a `history/` folder next to `app.py` and they will be loaded automatically.

**Option B** — upload them using the sidebar.
""")
    st.stop()


# load watch history

with st.spinner("Loading watch history..."):
    df, watch_meta = load_watch_history(watch_file)

if df.empty:
    st.error("No watch history found in this file")
    st.stop()

if "api_categories" not in st.session_state:
    st.session_state["api_categories"] = {}
    st.session_state["api_key_used"] = ""

if api_key != st.session_state["api_key_used"]:
    st.session_state["api_categories"] = {}
    st.session_state["api_key_used"] = api_key

api_results = st.session_state["api_categories"] or None
df = add_categories(df, api_results=api_results)

api_was_used = "category_source" in df.columns and (df["category_source"] == "api").any()

# fetch from api if button was clicked
if st.session_state.get("fetch_requested") and api_key and not api_was_used:
    st.session_state["fetch_requested"] = False
    video_ids = df["video_id"].dropna().unique().tolist()

    with st.spinner("Fetching from YouTube API..."):
        try:
            api_results = fetch_categories(video_ids, api_key)
            st.session_state["api_categories"] = api_results
            st.session_state["api_key_used"] = api_key
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"API error: {e}")

shorts_removed = 0

if exclude_shorts and "is_short" in df.columns:
    shorts_removed = int(df["is_short"].sum())
    df = df[~df["is_short"]].copy()


# run analysis

df_with_sessions = detect_sessions(df, gap_minutes=30)
sessions  = session_stats(df_with_sessions)

stats = summary_stats(df)
sess_sum = session_summary(sessions)
streaks = watch_streaks(df)
wt = watch_time_stats(df)
top_category = df["category"].value_counts().idxmax()

# search history (optional)

sdf         = None
search_meta = None

if search_file is not None:
    with st.spinner("Loading search history..."):
        sdf, search_meta = load_search_history(search_file)

    if sdf.empty:
        st.warning("No search history found in that file")
        sdf = None


# header

st.title("▶ Your YouTube Wrapped")
st.caption(f"{stats['date_from']} to {stats['date_to']} · {stats['days_span']} days")

if watch_meta["ads"] > 0 or watch_meta["other"] > 0:
    st.info(f"Removed {watch_meta['ads']} ad entries and {watch_meta['other']} other entries")

if shorts_removed > 0:
    st.info(f"Removed {shorts_removed} shorts")

if sdf is not None:
    tab_watch, tab_search = st.tabs(["Watch History", "Search History"])
else:
    tab_watch = st.tabs(["Watch History"])[0]


with tab_watch:

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    c1.metric("Videos watched", f"{stats['total_videos']:,}")
    c2.metric("Unique channels", f"{stats['unique_channels']:,}")
    c3.metric("Avg / day", stats["avg_per_day"])
    c4.metric("Longest streak", f"{streaks['longest']} days")
    c5.metric("Main category", top_category)
    c6.metric("Biggest binge", f"{sess_sum['longest_n_videos']} videos")

    if wt["has_data"]:
        st.divider()
        w1, w2, w3 = st.columns(3)

        w1.metric("Estimated watch time", wt["formatted"])
        w2.metric("Avg video length", f"{wt['avg_video_min']} min")
        w3.metric("Total hours", wt["total_hours"])

    st.divider()
    st.subheader("How much do you watch?")

    monthly = monthly_activity(df)

    fig_timeline = px.bar(
        monthly,
        x="year_month",
        y="count",
        labels={"year_month": "", "count": "Videos watched"},
        color_discrete_sequence=["#e63946"]
    )
    fig_timeline.update_layout(
        bargap=0.1,
        margin=dict(t=20, b=0),
    )
    st.plotly_chart(fig_timeline, use_container_width=True)

    st.divider()
    st.subheader("When do you watch?")

    col_heat, col_circ = st.columns([3, 1])

    with col_heat:
        heat = heatmap_data(df)

        fig_heat = go.Figure(
            go.Heatmap(
                z=heat.values,
                x=[f"{h:02d}:00" for h in heat.columns],
                y=heat.index.tolist(),
                colorscale="Reds",
            )
        )
        fig_heat.update_layout(
            height=260,
            margin=dict(t=10, b=10),
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with col_circ:
        circ = time_of_day(df)

        fig_circ = px.bar(
            circ,
            x="pct",
            y="Time block",
            orientation="h",
            color="Time block",
            labels={"pct": "%", "Time block": ""},
            text="pct"
        )
        fig_circ.update_traces(texttemplate="%{text}%", textposition="outside")
        fig_circ.update_layout(
            showlegend=False,
            height=260,
            xaxis=dict(range=[0, 65]),
            margin=dict(t=10, b=10, r=60),
        )
        st.plotly_chart(fig_circ, use_container_width=True)

    st.divider()
    st.subheader("How do you watch?")

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total sessions", f"{sess_sum['n_sessions']:,}")
    s2.metric("Avg videos / session", sess_sum["avg_videos"])
    s3.metric("Avg session duration", f"{sess_sum['avg_duration_min']} min")
    s4.metric("Biggest binge", f"{sess_sum['longest_n_videos']} videos")

    dist = session_length_distribution(sessions)

    fig_dist = px.bar(
        dist,
        x="Session length (videos)",
        y="Sessions",
        color_discrete_sequence=["#2a9d8f"],
        text="Sessions"
    )
    fig_dist.update_traces(textposition="outside")
    fig_dist.update_layout(
        xaxis_type="category",
        margin=dict(t=20, b=0),
    )
    st.plotly_chart(fig_dist, use_container_width=True)

    st.markdown("**Watching streaks**")
    st.caption("A streak is a run of consecutive days with at least one video watched")

    str1, str2 = st.columns(2)
    str1.metric("Longest streak", f"{streaks['longest']} days")
    str2.metric("Current streak", f"{streaks['current']} days")

    st.divider()
    st.subheader("What do you watch?")

    api_was_used = "category_source" in df.columns and (df["category_source"] == "api").any()

    if api_was_used:
        st.caption("Using YouTube API categories where available")
    else:
        st.caption("Using keyword matching for categories")

    col_pie, col_table = st.columns(2)
    cat_df = category_distribution(df)

    with col_pie:
        fig_cat = px.pie(
            cat_df,
            names="Category",
            values="count",
            hole=0.4
        )
        fig_cat.update_traces(textposition="inside", textinfo="percent+label")
        fig_cat.update_layout(
            showlegend=False,
            margin=dict(t=10, b=10, l=10, r=10),
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with col_table:
        st.markdown("#### Category breakdown")

        total_videos = cat_df["count"].sum()
        breakdown_rows = []

        for _, row in cat_df.iterrows():
            user_pct = round(row["count"] / total_videos * 100, 1)
            breakdown_rows.append({
                "Category": row["Category"],
                "Videos":   row["count"],
                "Share":    f"{user_pct}%",
                "_pct":     user_pct,
            })

        breakdown_df = pd.DataFrame(breakdown_rows)
        breakdown_df = breakdown_df.sort_values("_pct", ascending=False)

        st.dataframe(
            breakdown_df[["Category", "Videos", "Share"]],
            use_container_width=True,
            hide_index=True
        )

    # only show this if data spans more than a year
    if df["year"].nunique() > 1:
        st.subheader("Category mix over time")

        cat_time = category_over_time(df)

        fig_area = px.area(
            cat_time,
            x="year_month",
            y="count",
            color="category",
            labels={"year_month": "", "count": "Videos", "category": "Category"},
        )
        fig_area.update_layout(
            margin=dict(t=10, b=0),
        )
        st.plotly_chart(fig_area, use_container_width=True)

    st.divider()
    st.subheader("Who do you watch?")

    n_channels = st.slider("Top N channels", 5, 30, 15)

    channels_df = top_channels(df, n=n_channels)

    fig_channels = px.bar(
        channels_df.sort_values("count"),
        x="count",
        y="Channel",
        orientation="h",
        color="count",
        color_continuous_scale="Reds",
        labels={"count": "Videos watched", "Channel": ""}
    )
    fig_channels.update_layout(
        height=max(300, n_channels * 30),
        showlegend=False,
        coloraxis_showscale=False,
        margin=dict(t=10, b=0),
    )
    st.plotly_chart(fig_channels, use_container_width=True)


# search history tab

if sdf is not None:
    with tab_search:

        sstats = search_summary_stats(sdf)

        sc1, sc2, sc3, sc4, sc5 = st.columns(5)
        sc1.metric("Total searches", f"{sstats['total_searches']:,}")
        sc2.metric("Unique queries", f"{sstats['unique_queries']:,}")
        sc3.metric("Avg / day", sstats["avg_per_day"])
        sc4.metric("Top query", sstats["top_query"])
        sc5.metric("Times searched", sstats["top_query_count"])

        if search_meta["skipped"] > 0:
            st.info(f"Skipped {search_meta['skipped']} non-search records from search file")
        st.divider()
        st.subheader("Search activity over time")

        s_monthly = search_monthly_activity(sdf)

        fig_s_timeline = px.bar(
            s_monthly,
            x="year_month",
            y="count",
            labels={"year_month": "", "count": "Searches"},
            color_discrete_sequence=["#457b9d"]
        )
        fig_s_timeline.update_layout(
            bargap=0.1,
            margin=dict(t=20, b=0),
        )
        st.plotly_chart(fig_s_timeline, use_container_width=True)

        st.subheader("When do you search?")

        s_heat = search_heatmap_data(sdf)

        fig_s_heat = go.Figure(
            go.Heatmap(
                z=s_heat.values,
                x=[f"{h:02d}:00" for h in s_heat.columns],
                y=s_heat.index.tolist(),
                colorscale="Blues",
            )
        )
        fig_s_heat.update_layout(
            height=280,
            margin=dict(t=10, b=10),
        )
        st.plotly_chart(fig_s_heat, use_container_width=True)

        st.divider()

        col_q, col_w = st.columns(2)

        with col_q:
            n_q = st.slider("Top N queries", 10, 40, 20, key="n_queries")

            q_df = top_queries(sdf, n=n_q)

            fig_q = px.bar(
                q_df.sort_values("Count"),
                x="Count",
                y="Query",
                orientation="h",
                color="Count",
                color_continuous_scale="Blues",
                labels={"Count": "Times searched", "Query": ""}
            )
            fig_q.update_layout(
                height=max(300, n_q * 25),
                showlegend=False,
                coloraxis_showscale=False,
                margin=dict(t=10, b=0),
            )
            st.plotly_chart(fig_q, use_container_width=True)

        with col_w:
            w_df = top_query_words(sdf, n=30)

            fig_w = px.bar(
                w_df.sort_values("Count"),
                x="Count",
                y="Word",
                orientation="h",
                color="Count",
                color_continuous_scale="Teal",
                labels={"Count": "Occurrences", "Word": ""}
            )
            fig_w.update_layout(
                height=max(300, 30 * 25),
                showlegend=False,
                coloraxis_showscale=False,
                margin=dict(t=10, b=0),
            )
            st.plotly_chart(fig_w, use_container_width=True)
