
import os
import json
from google import genai

def generate_script():
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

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

JSONのみで出力してください。

{
  "region": "トレンド雑学",
  "title": "動画タイトル",
  "script": "ナレーション原稿"
}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    result = response.text.strip()
    result = result.replace("```json", "").replace("```", "").strip()

    data = json.loads(result)

    os.makedirs("output", exist_ok=True)

    with open("output/script.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("新しい動画企画が完成！")
    print(data["title"])

if __name__ == "__main__":
    generate_script()
