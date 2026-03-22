# youtube_api.py - optional, fetches categories + duration from the youtube api
#
# the app already works with keyword categories but this gives better results.
# add_categories() is the main function the app calls - it uses keyword
# matching first then overwrites with api data if available.

import isodate
import requests
from p2_categories import assign_categories

# youtube returns category ids as numbers so we map them here
YOUTUBE_CATEGORY_MAP = {
    "1": "Film & Animation",
    "2": "Autos & Vehicles",
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "18": "Other",
    "19": "Travel & Events",
    "20": "Gaming",
    "21": "Other",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology",
    "29": "Other",
}

BATCH_SIZE = 50
API_URL = "https://www.googleapis.com/youtube/v3/videos"

# youtube gives duration in ISO 8601 (like PT4M33S)
# tried to parse it myself but gave up and found isodate on stackoverflow

def parse_duration(duration_str):
    if not duration_str:
        return None
    try:
        duration = isodate.parse_duration(duration_str)
        return int(duration.total_seconds())
    except Exception:
        return None

def fetch_categories(video_ids, api_key):
    unique_ids = []
    for vid in video_ids:
        if vid and vid not in unique_ids:
            unique_ids.append(vid)

    results = {}

    # api only allows 50 ids per request so we batch them
    start = 0
    while start < len(unique_ids):
        batch = unique_ids[start:start + BATCH_SIZE]

        params = {
            "part": "snippet,contentDetails",
            "id": ",".join(batch),
            "key": api_key,
        }
        try:
            response = requests.get(API_URL, params=params, timeout=10)
        except requests.exceptions.ConnectionError:
            raise RuntimeError("Could not connect to YouTube API")
        except requests.exceptions.Timeout:
            raise RuntimeError("YouTube API request timed out")

        if response.status_code != 200:
            raise RuntimeError("API error: " + str(response.status_code))
        data = response.json()

        for item in data.get("items", []):
            video_id = item.get("id", "")
            snippet = item.get("snippet", {})
            category_id = snippet.get("categoryId", "")
            our_category = YOUTUBE_CATEGORY_MAP.get(category_id, "Other")

            content_details = item.get("contentDetails", {})
            duration_str = content_details.get("duration", "")
            duration_seconds = parse_duration(duration_str)

            results[video_id] = {
                "category": our_category,
                "duration_sec": duration_seconds,
            }

        start = start + BATCH_SIZE
    return results

def add_categories(df, api_results=None):
    df = assign_categories(df)
    if api_results:
        df = apply_api_categories(df, api_results)
    return df


def apply_api_categories(df, api_results):
    df = df.copy()
    new_categories = []
    category_source = []
    durations = []
    is_short_flags = []

    for _, row in df.iterrows():
        vid_id = row.get("video_id")

        if vid_id and vid_id in api_results:
            api_data = api_results[vid_id]
            new_categories.append(api_data["category"])
            category_source.append("api")
            dur = api_data.get("duration_sec")
            durations.append(dur)

            # not a perfect way to detect shorts but 60sec seems reasonable
            if dur is not None and dur <= 60:
                is_short_flags.append(True)
            else:
                is_short_flags.append(False)
        else:
            new_categories.append(row["category"])
            category_source.append("keyword")
            durations.append(None)
            is_short_flags.append(False)

    df["category"] = new_categories
    df["category_source"] = category_source
    df["duration_sec"] = durations
    df["is_short"] = is_short_flags

    return df
