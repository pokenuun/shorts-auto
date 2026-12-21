import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

OUTPUT_DIR = Path("output")
SCRIPT_PATH = OUTPUT_DIR / "script.json"
HISTORY_PATH = OUTPUT_DIR / "used_topics.json"

FALLBACK_TOPICS = [
    # 名古屋市交通局（優先）
    {
        "region": "名古屋市交通局",
        "title": "名城線はなぜ日本唯一の地下鉄環状線？",
        "script": (
            "名古屋市営地下鉄の名城線は、日本唯一の環状線です。"
            "もともとは4号線として計画され、2004年に全線が開通しました。"
            "右回りと左回りで案内が分かれるのも特徴です。"
            "名古屋の主要エリアをぐるっと結ぶ便利な路線です。"
        ),
    },
    {
        "region": "名古屋市交通局",
        "title": "東山線の車両が黄色い理由",
        "script": (
            "地下鉄東山線のラインカラーは、視認性の高いウインザーイエローです。"
            "1957年の開業時から名古屋の都市交通を支えてきました。"
            "路線長や利用者の多さでも、市営地下鉄の顔と言えます。"
            "新型車両でも伝統のカラーがしっかり受け継がれています。"
        ),
    },
    {
        "region": "名古屋市交通局",
        "title": "桜通線のホームドアが全駅にある理由",
        "script": (
            "桜通線は全駅に可動式ホームドアが整備された路線として知られます。"
            "安全性の向上と乗降時間の安定化が大きな目的です。"
            "ワンマン運転の導入とも相性が良く、定時性を支えています。"
            "名古屋駅と徳重方面をスムーズにつなぎます。"
        ),
    },
    {
        "region": "名古屋市交通局",
        "title": "名港線の分岐の秘密",
        "script": (
            "名港線は金山から名古屋港へ向かう地下鉄路線です。"
            "途中の駅で名城線と直通運転を行う系統があり、乗り換えの手間を減らします。"
            "臨海部のレジャーやイベント輸送でも重要な役割を果たします。"
            "同じ市営地下鉄でも路線ごとの個性がはっきりしています。"
        ),
    },
    {
        "region": "名古屋市交通局",
        "title": "上飯田線はなぜ短い？",
        "script": (
            "上飯田線は平安通から上飯田までの、とても短い地下鉄路線です。"
            "名鉄小牧線と相互直通運転をするために整備されました。"
            "短い区間でも、郊外と市内中心部をつなぐ要になっています。"
            "路線図で見つけるとちょっと得した気分になる路線です。"
        ),
    },
    # 中京圏（名古屋市交通局のネタが尽きたときのメイン切替先）
    {
        "region": "中京圏",
        "title": "リニモはなぜ浮いて走る？",
        "script": (
            "愛知高速交通リニモは、日本初の常電導磁気浮上式リニア鉄道です。"
            "愛・地球博のアクセス路線として2005年に開業しました。"
            "勾配や曲線に強く、丘陵地の移動を快適にします。"
            "藤ヶ丘から八草まで、未来感のある走りが楽しめます。"
        ),
    },
    {
        "region": "中京圏",
        "title": "あおなみ線の意外な役割",
        "script": (
            "名古屋臨海高速鉄道あおなみ線は、名古屋駅と金城ふ頭を結びます。"
            "普段の通勤通学だけでなく、大型イベント時の輸送力が注目されます。"
            "高架区間が多く、車窓から港湾エリアの広がりを感じられます。"
            "中京圏の臨海アクセスを支える存在です。"
        ),
    },
    {
        "region": "中京圏",
        "title": "名鉄の赤い電車とパノラマカーの記憶",
        "script": (
            "名鉄といえばスカーレットレッドの車体が思い浮かびます。"
            "かつてのパノラマカーは前面展望で全国の鉄道ファンを魅了しました。"
            "広大な路線網で愛知と岐阜を結び、独自の運行形態を持ちます。"
            "今も中京圏の私鉄文化を象徴する存在です。"
        ),
    },
    {
        "region": "中京圏",
        "title": "JR東海の在来線と快速文化",
        "script": (
            "東海道本線の名古屋口は、新快速や特別快速など種別が多彩です。"
            "豊橋・岐阜・大垣方面へ長距離を速く結ぶダイヤが組まれています。"
            "新幹線と在来線の結節点として、中京圏の移動を支えます。"
            "時刻表を眺めるだけでも違いがわかりやすいエリアです。"
        ),
    },
]


def load_history() -> list[str]:
    if not HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(titles: list[str]) -> None:
    HISTORY_PATH.write_text(json.dumps(titles[-200:], ensure_ascii=False, indent=2), encoding="utf-8")


def clean_json_text(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


def generate_with_gemini(used_titles: list[str], prefer_chukyo: bool) -> dict | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    scope_instruction = (
        "名古屋市交通局のネタがほぼ出尽くしたため、今回は中京圏（JR東海・名鉄・あおなみ線・リニモ・養老鉄道など）をメインにしてください。"
        if prefer_chukyo
        else "今回は名古屋市交通局（地下鉄・市バス・車両・駅・歴史）をメインにしてください。"
    )

    prompt = f"""
YouTube Shorts向けの鉄道雑学台本をJSONのみで出力してください。
{scope_instruction}
条件:
- 字幕読み上げで35〜50秒程度になるよう、4〜5文で完結させる
- 途中で切れないよう、結論と締めの一文まで必ず書く
- 過去のタイトルと重複しない: {json.dumps(used_titles[-30:], ensure_ascii=False)}
出力形式:
{{"region": "名古屋市交通局", "title": "短いタイトル", "script": "1文目。2文目。3文目。4文目。"}}
""".strip()

    try:
        from google import genai  # type: ignore

        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = clean_json_text(resp.text or "")
        parsed = json.loads(text)
        if parsed.get("title") and parsed.get("script"):
            return {
                "region": str(parsed.get("region") or ("中京圏" if prefer_chukyo else "名古屋市交通局")),
                "title": str(parsed["title"]).strip(),
                "script": str(parsed["script"]).strip(),
            }
    except Exception as e:
        print(f"Gemini生成フォールバック: {e}")
    return None


def pick_fallback_topic(used_titles: list[str]) -> dict:
    used_set = set(used_titles)
    nagoya_unused = [t for t in FALLBACK_TOPICS if t["region"] == "名古屋市交通局" and t["title"] not in used_set]
    if nagoya_unused:
        return nagoya_unused[0]

    chukyo_unused = [t for t in FALLBACK_TOPICS if t["region"] != "名古屋市交通局" and t["title"] not in used_set]
    if chukyo_unused:
        return chukyo_unused[0]

    # 全プール消化後は履歴をリセットして中京圏メインから再開
    return FALLBACK_TOPICS[len(used_titles) % len(FALLBACK_TOPICS)]


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    used_titles = load_history()

    nagoya_used_count = sum(
        1 for t in FALLBACK_TOPICS if t["region"] == "名古屋市交通局" and t["title"] in set(used_titles)
    )
    prefer_chukyo = nagoya_used_count >= 5

    item = generate_with_gemini(used_titles, prefer_chukyo=prefer_chukyo)
    if not item:
        item = pick_fallback_topic(used_titles)

    if item["title"] in set(used_titles) and len(used_titles) >= len(FALLBACK_TOPICS):
        used_titles = []

    used_titles.append(item["title"])
    save_history(used_titles)

    payload = {
        "region": item["region"],
        "title": item["title"],
        "script": item["script"],
        "description": f"{item['region']}の鉄道雑学Shortsです。 #鉄道 #名古屋市交通局 #中京圏 #Shorts",
    }
    SCRIPT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"台本生成完了: [{payload['region']}] {payload['title']}")


if __name__ == "__main__":
    main()
