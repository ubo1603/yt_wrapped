# analysis.py - all the analysis functions
# takes a dataframe and returns dicts or dataframes for the charts

import pandas as pd

WEEKDAY_ORDER = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]

TIME_BLOCKS = [
    ("Morning",   list(range(5, 12))),
    ("Afternoon", list(range(12, 17))),
    ("Evening",   list(range(17, 22))),
    ("Night",     list(range(22, 24)) + list(range(0, 5))),
]

def summary_stats(df):
    date_min = df["time"].min()
    date_max = df["time"].max()

    days_span = max((date_max - date_min).days + 1, 1)
    channel_counts = df["channel"].value_counts()

    if len(channel_counts) > 0:
        top_channel = channel_counts.index[0]
        top_channel_count = int(channel_counts.iloc[0])
    else:
        top_channel = "N/A"
        top_channel_count = 0

    peak_hour = df["hour"].value_counts().idxmax()
    peak_weekday = df["weekday"].value_counts().idxmax()
    missing_channel_pct = round(df["channel"].isna().mean() * 100, 1)
    return {
        "total_videos": len(df),
        "date_from": date_min.strftime("%b %d, %Y"),
        "date_to": date_max.strftime("%b %d, %Y"),
        "days_span": days_span,
        "avg_per_day": round(len(df) / days_span, 1),
        "unique_channels": int(df["channel"].nunique()),
        "top_channel": top_channel,
        "top_channel_count": top_channel_count,
        "unique_videos": int(df["video_id"].nunique()),
        "no_channel_pct": missing_channel_pct,
        "peak_hour": peak_hour,
        "peak_weekday": peak_weekday,
    }

def monthly_activity(df):
    monthly = df.groupby("year_month").size().reset_index(name="count")
    monthly["year_month"] = monthly["year_month"].dt.to_timestamp()
    monthly = monthly.sort_values("year_month")
    return monthly

def heatmap_data(df):
    counts = df.groupby(["weekday", "hour"]).size().reset_index(name="count")
    pivot = counts.pivot(index="weekday", columns="hour", values="count").fillna(0)
    pivot = pivot.reindex(columns=range(24), fill_value=0)
    # reorder so monday is first
    ordered_days = []
    for day in WEEKDAY_ORDER:
        if day in pivot.index:
            ordered_days.append(day)
    pivot = pivot.reindex(ordered_days)
    return pivot

def top_channels(df, n=15):
    df_known = df[df["channel"].notna()]
    counts = df_known["channel"].value_counts().head(n)
    result = counts.reset_index()
    result.columns = ["Channel", "count"]
    return result

def category_distribution(df):
    counts = df.groupby("category").size().reset_index(name="count")
    counts = counts.rename(columns={"category": "Category"})
    counts = counts.sort_values("count", ascending=False)
    return counts

def category_over_time(df):
    grouped = df.groupby(["year_month", "category"]).size().reset_index(name="count")
    grouped["year_month"] = grouped["year_month"].dt.to_timestamp()
    return grouped

def time_of_day(df):
    # groups watching into morning/afternoon/evening/night
    def assign_block(hour):
        for block_name, hours in TIME_BLOCKS:
            if hour in hours:
                return block_name
        return "Night"
    block_labels = df["hour"].apply(assign_block)
    counts = block_labels.value_counts()
    block_order = [b[0] for b in TIME_BLOCKS]
    result = counts.reindex(block_order, fill_value=0).rename_axis("Time block").reset_index(name="count")
    total = result["count"].sum()
    if total > 0:
        result["pct"] = (result["count"] / total * 100).round(1)
    else:
        result["pct"] = 0.0
    return result

def detect_sessions(df, gap_minutes=30):
    # if the gap between two videos is bigger than gap_minutes, new session
    df = df.sort_values("time").copy()
    time_gap = df["time"].diff()
    threshold = pd.Timedelta(minutes=gap_minutes)

    session_ids = []
    current_id = 0
    for i in range(len(df)):
        gap = time_gap.iloc[i]
        if pd.isna(gap) or gap > threshold:
            current_id = current_id + 1
        session_ids.append(current_id)
    df["session_id"] = session_ids
    return df

def session_stats(df_with_sessions):
    sessions = df_with_sessions.groupby("session_id").agg(
        start=("time", "min"),
        end=("time", "max"),
        n_videos=("title", "count"),
    ).reset_index()
    sessions["duration_min"] = (
        (sessions["end"] - sessions["start"]).dt.total_seconds() / 60
    )
    sessions["date"] = sessions["start"].dt.tz_convert(None).dt.date
    return sessions

def session_summary(sessions):
    longest_row = sessions.loc[sessions["n_videos"].idxmax()]
    return {
        "n_sessions": len(sessions),
        "avg_videos": round(sessions["n_videos"].mean(), 1),
        "median_videos": int(sessions["n_videos"].median()),
        "avg_duration_min": round(sessions["duration_min"].mean(), 1),
        "longest_n_videos": int(longest_row["n_videos"]),
        "longest_duration_min": round(longest_row["duration_min"], 0),
        "longest_date": pd.Timestamp(longest_row["start"]).strftime("%b %d, %Y"),
        "pct_solo": round((sessions["n_videos"] == 1).mean() * 100, 1),
    }

def session_length_distribution(sessions):
    labels = ["1", "2", "3", "4-5", "6-10", "11-20", "21-50", "50+"]
    buckets = []
    for _, row in sessions.iterrows():
        n = row["n_videos"]
        if n <= 1:
            buckets.append("1")
        elif n <= 2:
            buckets.append("2")
        elif n <= 3:
            buckets.append("3")
        elif n <= 5:
            buckets.append("4-5")
        elif n <= 10:
            buckets.append("6-10")
        elif n <= 20:
            buckets.append("11-20")
        elif n <= 50:
            buckets.append("21-50")
        else:
            buckets.append("50+")
    sessions = sessions.copy()
    sessions["bucket"] = buckets

    bucket_counts = {}
    for label in labels:
        bucket_counts[label] = 0
    for b in buckets:
        bucket_counts[b] = bucket_counts[b] + 1
    rows = []
    for label in labels:
        rows.append({"Session length (videos)": label, "Sessions": bucket_counts[label]})
    counts = pd.DataFrame(rows)
    return counts


def watch_streaks(df):
    # finds longest streak and current streak of consecutive days watched
    dates = sorted(set(df["date"].tolist()))
    if not dates:
        return {"longest": 0, "current": 0}

    longest_streak = 1
    current_streak = 1

    for i in range(1, len(dates)):
        gap = (dates[i] - dates[i - 1]).days
        if gap == 1:
            current_streak += 1
            if current_streak > longest_streak:
                longest_streak = current_streak
        else:
            current_streak = 1

    # walk backwards from last date for the recent streak
    recent_streak = 1
    for i in range(len(dates) - 1, 0, -1):
        gap = (dates[i] - dates[i - 1]).days
        if gap == 1:
            recent_streak += 1
        else:
            break

    return {"longest": longest_streak, "current": recent_streak}


def watch_time_stats(df):
    # only works with api data since thats where duration comes from
    if "duration_sec" not in df.columns:
        return {"has_data": False}

    valid = df["duration_sec"].dropna()

    if len(valid) == 0:
        return {"has_data": False}

    total_sec = int(valid.sum())

    days    = total_sec // 86400
    hours   = (total_sec % 86400) // 3600
    minutes = (total_sec % 3600) // 60

    if days > 0:
        formatted = f"{days} days {hours} hours"
    elif hours > 0:
        formatted = f"{hours} hours {minutes} min"
    else:
        formatted = f"{minutes} min"

    return {
        "has_data": True,
        "formatted": formatted,
        "total_hours": round(total_sec / 3600, 1),
        "avg_video_min": round(valid.mean() / 60, 1),
        "covered_pct": round(len(valid) / len(df) * 100, 1),
    }


# search history stuff below

def search_summary_stats(df):

    date_min = df["time"].min()
    date_max = df["time"].max()
    days_span = max((date_max - date_min).days + 1, 1)

    query_counts = df["query_lower"].value_counts()

    if len(query_counts) > 0:
        top_query = query_counts.index[0]
        top_query_count = int(query_counts.iloc[0])
    else:
        top_query = "N/A"
        top_query_count = 0

    return {
        "total_searches": len(df),
        "unique_queries": int(df["query_lower"].nunique()),
        "date_from": date_min.strftime("%b %d, %Y"),
        "date_to": date_max.strftime("%b %d, %Y"),
        "days_span": days_span,
        "avg_per_day": round(len(df) / days_span, 1),
        "top_query": top_query,
        "top_query_count": top_query_count,
    }


def top_queries(df, n=20):
    counts = df["query_lower"].value_counts().head(n).reset_index()
    counts.columns = ["Query", "Count"]
    return counts


def top_query_words(df, n=30):
    # splits queries into words and counts them, minus common stopwords

    stopwords = {
        "the", "a", "an", "and", "or", "in", "on", "to", "for", "of",
        "is", "it", "i", "my", "how", "what", "this", "that", "with",
    }

    all_words = []

    for query in df["query_lower"]:
        words = str(query).split()

        for word in words:
            word = word.strip(".,!?\"'()[]")

            if len(word) > 1 and word not in stopwords:
                all_words.append(word)

    if len(all_words) == 0:
        return pd.DataFrame(columns=["Word", "Count"])

    counts = pd.Series(all_words).value_counts().head(n).reset_index()
    counts.columns = ["Word", "Count"]

    return counts


def search_monthly_activity(df):
    monthly = df.groupby("year_month").size().reset_index(name="count")
    monthly["year_month"] = monthly["year_month"].dt.to_timestamp()
    return monthly.sort_values("year_month")


def search_heatmap_data(df):
    counts = df.groupby(["weekday", "hour"]).size().reset_index(name="count")
    pivot = counts.pivot(index="weekday", columns="hour", values="count").fillna(0)
    pivot = pivot.reindex(columns=range(24), fill_value=0)

    ordered_days = []
    for day in WEEKDAY_ORDER:
        if day in pivot.index:
            ordered_days.append(day)
    pivot = pivot.reindex(ordered_days)

    return pivot
