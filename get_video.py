
import os
import json
import requests
import subprocess
import html
import re

API_URL = "https://commons.wikimedia.org/w/api.php"

def get_video():
    os.makedirs("output", exist_ok=True)

    with open("output/script.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    title = data.get("title", "interesting facts")

    # 日本語タイトルを検索用に簡略化
    keywords = re.sub(r"[^\w\s]", " ", title)
    keywords = keywords.strip()

    queries = [keywords, "interesting facts"]

    for query in queries:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": f"filetype:video {query}",
            "srnamespace": 6,
            "srlimit": 20,
            "format": "json"
        }

        response = requests.get(API_URL, params=params, timeout=30)
        response.raise_for_status()

        results = response.json().get("query", {}).get("search", [])

        for item in results:
            page_params = {
                "action": "query",
                "titles": item["title"],
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "format": "json"
            }

            page_response = requests.get(
                API_URL, params=page_params, timeout=30
            )
            page_response.raise_for_status()

            pages = page_response.json().get(
                "query", {}
            ).get("pages", {})

            for page in pages.values():
                info = page.get("imageinfo", [{}])[0]
                url = info.get("url", "")
                metadata = info.get("extmetadata", {})

                license_name = html.unescape(
                    metadata.get("LicenseShortName", {}).get("value", "")
                )

                if not url.lower().endswith((".webm", ".ogv", ".mp4")):
                    continue

                if not any(x in license_name.lower()
                           for x in ["cc0", "public domain"]):
                    continue

                video = requests.get(url, timeout=90)
                video.raise_for_status()

                with open("output/source_video", "wb") as f:
                    f.write(video.content)

                subprocess.run([
                    "ffmpeg", "-y",
                    "-i", "output/source_video",
                    "-an",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "output/background.mp4"
                ], check=True)

                with open("output/source.txt", "w", encoding="utf-8") as f:
                    f.write("素材名: " + page["title"] + "\n")
                    f.write("ライセンス: " + license_name + "\n")
                    f.write("素材URL: " + url + "\n")

                print("動画素材を取得しました！")
                return

    raise RuntimeError("利用できる動画素材が見つかりませんでした")

if __name__ == "__main__":
    get_video()
