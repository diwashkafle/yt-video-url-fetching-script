import requests

API_KEY = "AIzaSyCE8Utxn3gj0CxF631CW4nPFSHSzLga76c"
HANDLE = "starterstory"  # lowercase, no @

# Step 1: Resolve handle to channel ID
ch = requests.get(
    "https://www.googleapis.com/youtube/v3/channels",
    params={"part": "contentDetails", "forHandle": HANDLE, "key": API_KEY}
).json()

uploads_id = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

# Step 2: Fetch last 50 videos
videos = []
page_token = None

while len(videos) < 50:
    params = {
        "part": "snippet",
        "playlistId": uploads_id,
        "maxResults": 50,
        "key": API_KEY,
    }
    if page_token:
        params["pageToken"] = page_token

    res = requests.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        params=params
    ).json()

    for item in res.get("items", []):
        vid_id = item["snippet"]["resourceId"]["videoId"]
        title = item["snippet"]["title"]
        videos.append((title, f"https://youtube.com/watch?v={vid_id}"))
        if len(videos) >= 50:
            break

    page_token = res.get("nextPageToken")
    if not page_token:
        break

# Step 3: Print results
for i, (title, url) in enumerate(videos, 1):
    print(f"{url}\n")