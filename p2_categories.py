# categories.py - assigns a category to each video using keywords
#
# two approaches: this file does keyword matching (works offline),
# and p3_youtube_api.py can fetch the real categories from the api
#
# used chatgpt to help come up with the initial keyword lists then
# tweaked them myself after testing on a few datasets.
# tried to use the same categories as the youtube api for consistancy.
#
# order matters - first match wins

CATEGORY_RULES = [

    ("Music", [
        "official video",
        "official audio",
        "official mv",
        "lyric video",
        "lyrics",
        "music video",
        "ft.",
        "feat.",
        "remix",
        "live performance",
        "concert",
        "vevo",
        "ost",
        "soundtrack",
        "album",
        "single release",
        "unplugged",
        "acoustic version",
    ]),

    ("Gaming", [
        "gameplay",
        "playthrough",
        "let's play",
        "lets play",
        "speedrun",
        "walkthrough",
        "gaming",
        " game ",
        "gamer",
        "playstation",
        "xbox",
        "nintendo",
        "minecraft",
        "fortnite",
        "valorant",
        "league of legends",
        "esports",
        "stream highlights",
        "game review",
        "patch notes",
        "tier list",
    ]),

    ("Sports", [
        "highlights",
        "match highlights",
        "nba",
        "nfl",
        "fifa",
        "ucl",
        "champions league",
        "bundesliga",
        "premier league",
        "la liga",
        "serie a",
        "formula 1",
        " f1 ",
        "olympics",
        "world cup",
        "hat trick",
        "grand slam",
        "mma",
        "ufc",
        "boxing",
    ]),

    ("Science & Technology", [
        "unboxing",
        " tech ",
        "programming",
        "coding",
        "developer",
        "python tutorial",
        "javascript",
        "typescript",
        "software",
        "hardware",
        "iphone",
        "android",
        "laptop review",
        "pc build",
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "neural network",
        "large language model",
        "llm",
        " gpt",
        "startup",
        "gadget",
        "smartphone review",
        "vs test",
    ]),

    ("Education", [
        "tutorial",
        "how to ",
        "explained",
        "learn ",
        " learning",
        "course",
        "lecture",
        "science",
        "mathematics",
        "history of",
        "geography",
        "biology",
        "chemistry",
        "physics",
        "university",
        "study with me",
        "exam prep",
        "crash course",
        "ted talk",
        "documentary",
        "lesson",
        "guide to",
        "introduction to",
        "beginner's guide",
        "chess",
        " elo ",
        "opening theory",
        "grandmaster",
        "checkmate",
        "i learned",
        "learning to",
        "i taught myself",
        "days to learn",
        "hours to learn",
        "skill in",
        "became a",
        "mastered",
    ]),

    ("News & Politics", [
        " news",
        "breaking",
        " report",
        "politics",
        "election",
        "government",
        " war ",
        " crisis",
        "update:",
        "world news",
        "economy",
        "policy",
        "debate",
        "press conference",
        "interview with",
        "analysis:",
        "explained:",
        "what happened",
    ]),

    ("Travel & Events", [
        "travel",
        "vlog",
        "tour of",
        "trip to",
        "visiting",
        "explore",
        "adventure",
        "backpacking",
        "digital nomad",
        "moving to",
        "living in",
    ]),

    ("Howto & Style", [
        "day in my life",
        "life in ",
        "morning routine",
        "apartment tour",
        "week in my life",
        "recipe",
        "cooking",
        "baking",
        " bake ",
        "kitchen",
        "chef",
        "meal prep",
        " food",
        "eating",
        "restaurant",
        "taste test",
        "mukbang",
        "cuisine",
        "street food",
        "what i eat",
    ]),

    ("People & Blogs", [
        "vlog",
        "storytime",
        "irl",
        "podcast",
        "stream",
        "reddit",
        "i spent",
        "i tried",
        "we tried",
        "24 hours",
        "days in",
    ]),

    ("Comedy", [
        "funny",
        "comedy",
        "prank",
        "meme",
        "roast",
        "skit",
        "parody",
        "stand up",
        "standup",
        "fail",
        "try not to laugh",
        "funniest",
        "reacts",
        "reacting",
        "reagiert",
    ]),

    ("Entertainment", [
        "challenge",
        "reaction",
        "compilation",
        "best moments",
        "twitch clip",
        "exposed",
        "beef",
        "drama",
        "shorts",
        "vs ",
        " vs.",
        "battle",
        "ranked",
        "tier",
        "called out",
        "movie review",
        "film review",
        "show review",
        "series review",
    ]),

    ("Autos & Vehicles", [
        "car review",
        "cars",
        "supercar",
        "motorcycle",
        "bike review",
        "vehicle",
        "tesla",
        "drifting",
        "formula drift",
    ]),

    ("Pets & Animals", [
        "dog",
        "cat",
        "pets",
        "animal rescue",
        "puppy",
        "kitten",
        "wildlife",
    ]),

    ("Film & Animation", [
        "animation",
        "animated",
        "short film",
        "fan animation",
        "cinematic",
    ]),
]


def classify(title, channel):
    if channel is None:
        channel = ""

    text = (title + " " + channel).lower()

    for category, words in CATEGORY_RULES:
        for word in words:
            if word in text:
                return category
    return "Other"

def assign_categories(df):
    df = df.copy()
    categories = []
    for _, row in df.iterrows():
        category = classify(row["title"], row["channel"])
        categories.append(category)
    df["category"] = categories

    return df
