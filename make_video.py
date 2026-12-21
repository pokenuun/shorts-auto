import os
import json
import subprocess
import textwrap

def make_video():
    video = "output/background.webm"
    script = "output/script.json"
    output = "output/shorts.mp4"

    if not os.path.exists(video) or not os.path.exists(script):
        print("動画素材または台本がありません")
        return

    with open(script, "r", encoding="utf-8") as f:
        data = json.load(f)

    caption = "\n".join(
        textwrap.wrap(data["script"], width=14)
    )

    with open("output/captions.txt", "w", encoding="utf-8") as f:
        f.write(caption)

    command = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", video,
        "-t", "40",
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:"
        "textfile=output/captions.txt:"
        "fontcolor=white:fontsize=52:"
        "borderw=3:bordercolor=black:"
        "x=(w-text_w)/2:y=(h-text_h)/2:"
        "box=1:boxcolor=black@0.45:boxborderw=25",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        output
    ]

    subprocess.run(command, check=True)

    print("動画が完成しました！")
    print(output)

if __name__ == "__main__":
    make_video()
