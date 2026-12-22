
import os
import json
from google import genai

def generate_script():
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEYが設定されていません")

    client = genai.Client(api_key=api_key)

    history_path = "output/used_topics.json"
    used = []
    if os.path.exists(history_path):
        with open(history_path, "r", encoding="utf-8") as f:
            used = json.load(f)

    prompt = """
あなたはYouTube Shortsの企画・分析専門家です。

日本の視聴者向けに、幅広いジャンルから
再生数が伸びる可能性のある動画を1本企画してください。

ジャンル：
雑学、科学、動物、歴史、世界の謎、心理学、
お金、生活、テクノロジー、驚きの事実など。

条件：
・意外性のあるテーマ
・最初の3秒で興味を引く
・30〜45秒程度
・最後まで見たくなる構成
・正確な情報を使う
・他の動画の台本をコピーしない
・自然な日本語のナレーション
・タイトルは短く魅力的にする

次の形式のJSONだけを出力してください。

{
  "region": "トレンド雑学",
  "title": "動画タイトル",
  "script": "ナレーション原稿",
  "description": "動画の内容に合った説明文（2〜3文）",
  "tags": ["内容に合ったタグ", "5個程度"]
}
"""

    if used:
        prompt += "\n次のテーマは投稿済みです。同じ題材は避けてください：\n"
        prompt += "\n".join(f"- {t}" for t in used[-200:])

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    result = response.text.strip()
    result = result.replace("```json", "").replace("```", "").strip()

    data = json.loads(result)

    required = ["region", "title", "script"]
    for key in required:
        if not data.get(key):
            raise ValueError(f"生成データに{key}がありません")

    os.makedirs("output", exist_ok=True)

    with open("output/script.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # この変更は、アップロード成功後にワークフローがコミットする
    used.append(data["title"])
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(used, f, ensure_ascii=False, indent=2)

    print("新しい動画企画が完成！")
    print("タイトル:", data["title"])


if __name__ == "__main__":
    generate_script()
