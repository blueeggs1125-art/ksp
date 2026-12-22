
import os
import json
import sys
from pathlib import Path

import requests

HOST = "https://kards.live.1939api.com"
SESSION_URL = f"{HOST}/session"
STORE_URL = f"{HOST}/store/v2/"

API_KEY = os.environ.get("KARDS_API_KEY")
SESSION_PAYLOAD = os.environ.get("SESSION_PAYLOAD_JSON")

USER_AGENT = (
    "kards/++UE5+Release-5.6-Fork-CL-0 "
    "(http-eventloop) Windows/10.0.26300.1.256.64bit"
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "store_v2.json"


def main():
    if not API_KEY or not SESSION_PAYLOAD:
        raise RuntimeError("缺少 GitHub Secrets")

    payload = json.loads(SESSION_PAYLOAD)

    headers = {
        "X-Api-Key": API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }

    session = requests.Session()

    print("[INFO] 正在获取 Session...")
    print("[DEBUG] API Key 是否存在:", bool(API_KEY))
print("[DEBUG] Payload 顶层字段:", list(payload.keys()))
print("[DEBUG] User-Agent:", USER_AGENT)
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

    print("[INFO] 正在获取商店...")
    store_headers = {
        **headers,
        "Authorization": f"JWT {jwt}"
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

    print("[OK] 商店数据更新成功")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}")
        sys.exit(1)
