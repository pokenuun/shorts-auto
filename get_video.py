import os
import json
import subprocess


def create_background_video(out_path: str) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=c=0x101820:s=1080x1920:d=30:r=30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        out_path,
    ]
    subprocess.run(cmd, check=True)


def main():
    os.makedirs("output", exist_ok=True)
    out_path = "output/video.mp4"

    fallback = os.environ.get("FALLBACK_VIDEO_PATH", "assets/fallback.mp4")
    if os.path.exists(fallback) and os.path.getsize(fallback) > 0:
        with open(fallback, "rb") as src, open(out_path, "wb") as dst:
            dst.write(src.read())
        source = "fallback"
    else:
        create_background_video(out_path)
        source = "ffmpeg_bg"

    with open("output/video_meta.json", "w", encoding="utf-8") as f:
        json.dump({"source": source, "file": out_path}, f, ensure_ascii=False, indent=2)

    print(f"動画素材を用意しました: {out_path} ({source})")


if __name__ == "__main__":
    main()
