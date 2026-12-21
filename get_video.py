
import os
import json
import requests
import subprocess
import html
import re

API_URL = "https://commons.wikimedia.org/w/api.php"

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "ShortsAuto/1.0 (YouTube Shorts automation)"
})

def get_video():
    os.makedirs("output", exist_ok=True)

    with open("output/script.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    title = data.get("title", "interesting facts")
    keywords = re.sub(r"[^\w\s]", " ", title).strip()

    queries = [keywords, "interesting facts"]

    for query in queries:
        try:
            params = {
                "action": "query",
                "list": "search",
                "srsearch": f"filetype:video {query}",
                "srnamespace": 6,
                "srlimit": 20,
                "format": "json"
            }

            response = SESSION.get(
                API_URL, params=params, timeout=30
            )
            response.raise_for_status()

            results = response.json().get(
                "query", {}
            ).get("search", [])

            for item in results:
                page_params = {
                    "action": "query",
                    "titles": item["title"],
                    "prop": "imageinfo",
                    "iiprop": "url|extmetadata",
                    "format": "json"
                }

                page_response = SESSION.get(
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
                        metadata.get(
                            "LicenseShortName", {}
                        ).get("value", "")
                    )

                    if not url.lower().endswith(
                        (".webm", ".ogv", ".mp4")
                    ):
                        continue

                    if not any(
                        x in license_name.lower()
                        for x in ["cc0", "public domain"]
                    ):
                        continue

                    video = SESSION.get(url, timeout=90)
                    video.raise_for_status()

                    with open(
                        "output/source_video", "wb"
                    ) as f:
                        f.write(video.content)

                    subprocess.run([
                        "ffmpeg", "-y",
                        "-i", "output/source_video",
                        "-an",
                        "-c:v", "libx264",
                        "-pix_fmt", "yuv420p",
                        "output/background.mp4"
                    ], check=True)

                    print("動画素材を取得しました！")
                    return

        except requests.RequestException as e:
            print("素材サイトへの接続に失敗:", e)
            break

    print("素材なしで動画を作成します。")
    print("背景は自動でシンプルな背景になります。")


if __name__ == "__main__":
    get_video()
