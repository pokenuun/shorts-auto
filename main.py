import os
import json
from google import genai

def generate_script():
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    prompt = """
あなたは日本の鉄道に詳しいYouTube Shortsの構成作家です。

日本の電車・鉄道に関する雑学動画の台本を1本作成してください。

条件：
・30〜45秒程度
・冒頭で視聴者の興味を引く
・初心者にもわかりやすい日本語
・事実に基づいた内容にする
・不確かな情報は断定しない
・最後に短い締めの言葉を入れる
・ナレーション原稿のみを作成する

JSON形式で出力してください。
{
  "title": "動画タイトル",
  "script": "台本"
}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    result = response.text.strip()
    result = result.replace("```json", "").replace("```", "").strip()

    data = json.loads(result)

    os.makedirs("output", exist_ok=True)

    with open("output/script.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("台本を作成しました！")
    print(data["title"])

if __name__ == "__main__":
    generate_script()
