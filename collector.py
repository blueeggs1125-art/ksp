
import os
import json
import sys
from pathlib import Path

import requests

HOST = "https://kards.live.1939api.com"
SESSION_URL = f"{HOST}/session"
STORE_URL = f"{HOST}/store/v2/"

API_KEY = os.environ.get("KARDS_API_KEY")

USER_AGENT = (
    "kards/++UE5+Release-5.6-Fork-CL-0 "
    "(http-eventloop) Windows/10.0.26300.1.256.64bit"
)

BASE_DIR = Path(__file__).resolve().parent
PAYLOAD_FILE = BASE_DIR / "session_payload.json"
OUTPUT_FILE = BASE_DIR / "store_v2.json"


def main():
    if not API_KEY:
        raise RuntimeError("缺少 KARDS_API_KEY")

    if not PAYLOAD_FILE.exists():
        raise RuntimeError("找不到 session_payload.json")

    with PAYLOAD_FILE.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if not isinstance(payload, dict):
        raise RuntimeError("Session Payload 格式错误")

    headers = {
        "X-Api-Key": API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }

    session = requests.Session()

    print("[INFO] 正在获取 Session...")

    response = session.post(
        SESSION_URL,
        json=payload,
        headers=headers,
        timeout=30
    )
    response.raise_for_status()

    jwt = response.json().get("jwt")

    if not jwt:
        raise RuntimeError("没有获取到 JWT")

    print("[OK] Session 获取成功")

    print("[INFO] 正在获取商店...")

    store_headers = {
        **headers,
        "Authorization": f"JWT {jwt}",
    }

    response = session.get(
        STORE_URL,
        headers=store_headers,
        timeout=30
    )
    response.raise_for_status()

    store_data = response.json()

    if not isinstance(store_data, (dict, list)):
        raise RuntimeError("商店数据格式异常")

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(
            store_data,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("[OK] 商店数据保存成功")
    print("[INFO] 文件大小:", OUTPUT_FILE.stat().st_size, "bytes")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[ERROR]", type(e).__name__ + ":", e)
        sys.exit(1)
