import os
import json
import requests

HEADERS = {
    "User-Agent": "DailyRailwayShorts/1.0 (https://github.com/pokenuun/shorts-auto)",
    "Accept": "application/json",
}

API_URL = "https://commons.wikimedia.org/w/api.php"
PARAMS = {
    "action": "query",
    "generator": "search",
    "gsrsearch": "filetype:video Japanese train",
    "gsrnamespace": "6",
    "gsrlimit": "10",
    "prop": "imageinfo",
    "iiprop": "url|extmetadata",
    "format": "json",
}


def fetch_commons_candidates(timeout: int = 20) -> list[dict]:
    resp = requests.get(API_URL, params=PARAMS, headers=HEADERS, timeout=timeout)
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})
    results = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        url = infos[0].get("url")
        if url:
            results.append({"title": page.get("title", ""), "url": url})
    return results


def download_video(url: str, dest_path: str, timeout: int = 60) -> bool:
    try:
        with requests.get(url, headers=HEADERS, stream=True, timeout=timeout) as r:
            r.raise_for_status()
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        return True
    except requests.RequestException as e:
        print(f"動画ダウンロード失敗 ({url}): {e}")
        return False


def main():
    os.makedirs("output", exist_ok=True)
    out_path = "output/video.mp4"

    try:
        candidates = fetch_commons_candidates()
    except requests.HTTPError as e:
        print(f"Wikimedia API エラー: {e}")
        candidates = []

    for item in candidates:
        print(f"候補を試行中: {item['title']}")
        if download_video(item["url"], out_path):
            with open("output/video_meta.json", "w", encoding="utf-8") as f:
                json.dump(item, f, ensure_ascii=False, indent=2)
            print(f"保存完了: {out_path}")
            return

    # 403や取得失敗時でもワークフロー全体を止めないためのフォールバック
    fallback = os.environ.get("FALLBACK_VIDEO_PATH", "assets/fallback.mp4")
    if os.path.exists(fallback):
        with open(fallback, "rb") as src, open(out_path, "wb") as dst:
            dst.write(src.read())
        print(f"フォールバック素材を使用: {fallback}")
        return

    raise RuntimeError(
        "Wikimedia Commons から動画を取得できず、フォールバック素材も見つかりませんでした。"
    )


if __name__ == "__main__":
    main()
