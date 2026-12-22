import os
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

def upload_video():
    video_path = "output/shorts.mp4"
    script_path = "output/script.json"

    if not os.path.exists(video_path):
        print("動画ファイルがありません")
        return

    with open(script_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    def clean(text):
        return str(text).replace("<", "").replace(">", "").strip()

    title = clean(data["title"])[:100]
    description = clean(data.get("description") or title)[:1000] + "\n\n#Shorts"

    raw_tags = data.get("tags")
    if not isinstance(raw_tags, list):
        raw_tags = []
    tags = []
    for tag in raw_tags + ["雑学", "Shorts"]:
        tag = clean(tag).lstrip("#")[:30]
        if tag and tag not in tags:
            tags.append(tag)

    credentials = Credentials(
        None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )

    youtube = build(
        "youtube", "v3",
        credentials=credentials
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "27",
                "tags": tags[:10]
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False
            }
        },
        media_body=MediaFileUpload(
            video_path,
            mimetype="video/mp4",
            resumable=True
        )
    )

    response = request.execute()
    print("アップロード成功！")
    print(response["id"])

if __name__ == "__main__":
    upload_video()
