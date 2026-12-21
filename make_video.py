import glob
import json
import os
import subprocess
import textwrap


def find_video() -> str | None:
    for path in ["output/background.webm", "output/video.mp4", "assets/fallback.mp4"]:
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
    mp4s = sorted(glob.glob("output/*.mp4")) + sorted(glob.glob("output/*.webm"))
    return mp4s[0] if mp4s else None


def find_caption() -> str:
    script_path = "output/script.json"
    if os.path.exists(script_path) and os.path.getsize(script_path) > 0:
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            text = str(data.get("script") or data.get("title") or "Daily Railway Shorts")
            return "\n".join(textwrap.wrap(text, width=14))
        except Exception:
            pass
    return "Daily Railway Shorts"


def find_font() -> str | None:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKjp-Regular.otf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def make_video() -> None:
    os.makedirs("output", exist_ok=True)
    video = find_video()
    if not video:
        print("動画素材がありません")
        return

    caption = find_caption()
    caption_path = "output/captions.txt"
    with open(caption_path, "w", encoding="utf-8") as f:
        f.write(caption)

    output = "output/shorts.mp4"
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920"
    )
    font = find_font()
    if font:
        vf += (
            f",drawtext=fontfile={font}:"
            f"textfile={caption_path}:"
            "fontcolor=white:fontsize=52:"
            "borderw=3:bordercolor=black:"
            "x=(w-text_w)/2:y=(h-text_h)/2:"
            "box=1:boxcolor=black@0.45:boxborderw=25"
        )

    command = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", video,
        "-t", "40",
        "-vf", vf,
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        output,
    ]

    subprocess.run(command, check=True)
    print("動画が完成しました！")
    print(output)


if __name__ == "__main__":
    make_video()
