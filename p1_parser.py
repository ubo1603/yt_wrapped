# parser.py
# this file reads the youtube takeout json files
# and converts them into pandas dataframes that are easier to analyze

import json
import datetime
import pandas as pd


def load_watch_history(source):
# this function loads the watch-history.json file
# it works both with uploaded files (from streamlit) and normal file paths

    if isinstance(source, str):
        file = open(source, "r", encoding="utf-8")
        data = json.load(file)
        file.close()
    else:
        data = json.load(source)

    rows = []

    skipped_ads = 0
    skipped_other = 0

    for entry in data:

        title = entry.get("title", "")

        details = entry.get("details", [])

        is_ad = False

# loop through details to see if it says "From Google Ads"
        for item in details:
            if item.get("name") == "From Google Ads":
                is_ad = True

        if is_ad == True:
            skipped_ads = skipped_ads + 1
            continue

# normal watch history entries start with "Watched "
        if title.startswith("Watched ") == False:
            skipped_other = skipped_other + 1
            continue

        clean_title = title.replace("Watched ", "", 1)

        if clean_title.startswith("http"):
            skipped_other = skipped_other + 1
            continue

        title_url = entry.get("titleUrl", "")

        subtitles = entry.get("subtitles", [])

        channel_name = ""
        channel_url = ""

        if len(subtitles) > 0:
            channel_name = subtitles[0].get("name", "")
            channel_url = subtitles[0].get("url", "")

# extract the youtube video id from the url
        video_id = ""

        if "watch?v=" in title_url:
            part_after_watch = title_url.split("watch?v=")[1]
            video_id = part_after_watch.split("&")[0]

        row = {
            "title": clean_title,
            "video_id": video_id,
            "channel": channel_name,
            "channel_url": channel_url,
            "time": entry.get("time", ""),
            "url": title_url
        }

        rows.append(row)

# converting the list of rows into a pandas dataframe
    df = pd.DataFrame(rows)

    if len(df) > 0:

        df["time"] = pd.to_datetime(df["time"], format="ISO8601", utc=True)

# sort videos by time
        df = df.sort_values("time")

# convert UTC timestamps to local machine time
        local_tz = datetime.datetime.now().astimezone().tzinfo
        local_time = df["time"].dt.tz_convert(local_tz).dt.tz_localize(None)

# creating extra columns for analysis and charts
        df["year"] = local_time.dt.year
        df["month"] = local_time.dt.month
        df["hour"] = local_time.dt.hour
        df["weekday"] = local_time.dt.day_name()
        df["weekday_num"] = local_time.dt.dayofweek
        df["year_month"] = local_time.dt.to_period("M")
        df["date"] = local_time.dt.date

# reset index so it is clean after sorting
        df = df.reset_index(drop=True)

    meta = {
        "ads": skipped_ads,
        "other": skipped_other
    }

    return df, meta


def load_search_history(source):

    if isinstance(source, str):
        file = open(source, "r", encoding="utf-8")
        data = json.load(file)
        file.close()
    else:
        data = json.load(source)

    rows = []
    skipped = 0

    for entry in data:
        title = entry.get("title", "")

        if not title.startswith("Searched for "):
            skipped += 1
            continue

        query = title.replace("Searched for ", "", 1)

        rows.append({
            "query": query,
            "query_lower": query.lower().strip(),
            "time": entry.get("time", ""),
            "url": entry.get("titleUrl", "")
        })

    df = pd.DataFrame(rows)

    if len(df) > 0:

        df["time"] = pd.to_datetime(df["time"], format="ISO8601", utc=True)

        df = df.sort_values("time")

        local_time = df["time"].dt.tz_convert(None)

        df["year"] = local_time.dt.year
        df["month"] = local_time.dt.month
        df["hour"] = local_time.dt.hour
        df["weekday"] = local_time.dt.day_name()
        df["weekday_num"] = local_time.dt.dayofweek
        df["year_month"] = local_time.dt.to_period("M")
        df["date"] = local_time.dt.date

        df = df.reset_index(drop=True)

    meta = {
        "skipped": skipped
    }

    return df, meta