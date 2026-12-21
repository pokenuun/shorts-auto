
import os
import json
from google import genai

def generate_script():
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    prompt = """
あなたはYouTube Shorts専門のトレンド分析者です。

ジャンルを限定せず、幅広い分野から
多くの人が興味を持ちそうな動画テーマを1つ選んでください。

条件：
・意外性や驚きがある
・冒頭で興味を引く
・30〜45秒程度
・オリジナルの内容にする
・事実に基づき、不確かな情報は断定しない
・最後まで見たくなる構成
・日本語
・ナレーション原稿を作る

JSON形式のみで出力：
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

    print("トレンド動画の台本を作成しました！")
    print(data["title"])

if __name__ == "__main__":
    generate_script()
