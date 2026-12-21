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
                "title": data["title"],
                "description": "鉄道の雑学を紹介するShortsです！",
                "categoryId": "27",
                "tags": ["鉄道", "電車", "雑学", "Shorts"]
            },
            "status": {
                "privacyStatus": "private",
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
