import os
import requests
import html

API_URL = "https://commons.wikimedia.org/w/api.php"

def get_video():
    os.makedirs("output", exist_ok=True)

    queries = ["Japanese train", "train"]

    for query in queries:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:video {query}",
            "gsrnamespace": 6,
            "gsrlimit": 10,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "format": "json"
        }

        response = requests.get(
            API_URL, params=params, timeout=30
        )
        response.raise_for_status()

        pages = response.json().get("query", {}).get("pages", {})

        for page in pages.values():
            info = page.get("imageinfo", [{}])[0]
            url = info.get("url", "")
            metadata = info.get("extmetadata", {})

            license_name = html.unescape(
                metadata.get("LicenseShortName", {}).get("value", "")
            )

            if not url.lower().endswith((".webm", ".ogv")):
                continue

            if not any(x in license_name.lower()
                       for x in ["cc0", "cc by", "cc-by",
                                 "public domain"]):
                continue

            video = requests.get(url, timeout=60)
            video.raise_for_status()

            with open("output/background.webm", "wb") as f:
                f.write(video.content)

            with open("output/source.txt", "w", encoding="utf-8") as f:
                f.write("素材名: " + page["title"] + "\n")
                f.write("ライセンス: " + license_name + "\n")
                f.write("素材URL: " + url + "\n")

            print("動画素材を取得しました！")
            return

    print("利用できる動画素材が見つかりませんでした。")

if __name__ == "__main__":
    get_video()
