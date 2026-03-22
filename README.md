# YouTube Wrapped

Analyses your YouTube watch history and shows it in a dashboard.

## Setup

You need your YouTube data from Google Takeout (go to [youtube-takout](https://takeout.google.com/settings/takeout/custom/youtube) and follow these steps:
The app works only for english takeouts so if you want to use it you can temporarely change the language of your account to english.

1. click on multiple formats
<img width="701" height="444" alt="image" src="https://github.com/user-attachments/assets/69256a44-248d-44ad-8fae-53b759c7e85f" />

2. go all the way down change the setting from HTML to JSON
<img width="795" height="956" alt="image" src="https://github.com/user-attachments/assets/9a60ec27-cb69-48b5-9114-3f772b616473" />

3. click on All Youtube data included
<img width="761" height="956" alt="image" src="https://github.com/user-attachments/assets/96ee0594-8f73-4f5e-90f5-a8585d3e0201" />

4. select only "history"
<img width="1728" height="956" alt="image" src="https://github.com/user-attachments/assets/f439d2bc-19cb-4955-8b9c-71a87f4a152a" />

5. click on "go to next step"

6. make sure to send download link via email and create an export
<img width="773" height="826" alt="image" src="https://github.com/user-attachments/assets/a26dd2ba-640c-4db2-9613-5f9d9d18038b" />

After a few minutes the link for the export should arrive per email where you can download a zip file including the files necessary.

Put `watch-history.json` (and optionally `search-history.json`) in a folder called `history/` next to the scripts. Or you can upload them in the app sidebar.

Clone this repo and install the requirements
```
pip install -r requirements.txt
streamlit run p5_app.py
```

## Files

- `p1_parser.py` - loads the json files
- `p2_categories.py` - categorises videos with keyword matching
- `p3_youtube_api.py` - fetches real categories from youtube api (optional)
- `p4_analysis.py` - analysis functions
- `p5_app.py` - streamlit dashboard

## YouTube API

The app works without an API key (it guesses categories from keywords). If you have a YouTube Data API v3 key you can enter it in the sidebar for better categories + video duration data.

## Notes

- ONLY ENGLISH TAKEOUTS
- Google Takeout only gives you the last ~10,000 entries
- Some videos end up as "Other" if no keywords match
- Everything runs locally, nothing gets sent anywhere
