import os
import subprocess

def make_video():
    os.makedirs("output", exist_ok=True)

    video = "output/background.webm"
    script = "output/script.json"
    output = "output/shorts.mp4"

    if not os.path.exists(video):
        print("動画素材がありません")
        return

    if not os.path.exists(script):
        print("台本がありません")
        return

    import json

    with open(script, "r", encoding="utf-8") as f:
        data = json.load(f)

    title = data["title"]
    text = data["script"]

    # 字幕用テキストを作成
    with open("output/captions.txt", "w", encoding="utf-8") as f:
        f.write(text)

    print("タイトル:", title)
    print("字幕原稿を準備しました")
    print("次の工程で動画に字幕を合成します")

if __name__ == "__main__":
    make_video()
