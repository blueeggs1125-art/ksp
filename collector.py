
import os
import json
import sys
from pathlib import Path

import requests

# ==============================
# KARDS API
# ==============================

HOST = "https://kards.live.1939api.com"

SESSION_URL = f"{HOST}/session"
STORE_URL = f"{HOST}/store/v2/"

# 从 GitHub Secrets 读取
API_KEY = os.environ.get("KARDS_API_KEY")
SESSION_PAYLOAD = os.environ.get("SESSION_PAYLOAD_JSON")

USER_AGENT = (
    "kards/++UE5+Release-5.6-Fork-CL-0 "
    "(http-eventloop) Windows/10.0.26300.1.256.64bit"
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "store_v2.json"


def main():

    print("================================")
    print("       KARDS 商店采集器")
    print("================================")

    # 检查 Secrets
    if not API_KEY:
        raise RuntimeError("缺少 KARDS_API_KEY")

    if not SESSION_PAYLOAD:
        raise RuntimeError("缺少 SESSION_PAYLOAD_JSON")

    # 解析 Session Payload
    try:
        payload = json.loads(SESSION_PAYLOAD)
    except json.JSONDecodeError:
        raise RuntimeError("SESSION_PAYLOAD_JSON 格式错误")

    if not isinstance(payload, dict):
        raise RuntimeError("Session Payload 必须是 JSON 对象")

    print("[INFO] API Key 已读取")
    print("[INFO] Session Payload 已读取")
    print("[DEBUG] Payload 顶层字段:", list(payload.keys()))
    print("[DEBUG] User-Agent:", USER_AGENT)

    # 请求头
    headers = {
        "X-Api-Key": API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }

    session = requests.Session()

    # 获取 Session
    print("[INFO] 正在获取 Session...")

    response = session.post(
        SESSION_URL,
        json=payload,
        headers=headers,
        timeout=30
    )

    print("[INFO] Session HTTP 状态:", response.status_code)

    response.raise_for_status()

    result = response.json()

    jwt = result.get("jwt")

    if not jwt:
        raise RuntimeError("服务器没有返回 JWT")

    print("[OK] Session 获取成功")

    # 获取商店
    store_headers = {
        **headers,
        "Authorization": f"JWT {jwt}",
    }

    print("[INFO] 正在获取商店数据...")

    response = session.get(
        STORE_URL,
        headers=store_headers,
        timeout=30
    )

    print("[INFO] Store HTTP 状态:", response.status_code)

    response.raise_for_status()

    store_data = response.json()

    if not isinstance(store_data, (dict, list)):
        raise RuntimeError("商店数据格式异常")

    # 保存 JSON
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(
            store_data,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("[OK] 商店数据保存成功！")
    print("[INFO] 保存位置:", OUTPUT_FILE)
    print("[INFO] 文件大小:", OUTPUT_FILE.stat().st_size, "bytes")
    print("[INFO] 采集任务结束。")


if __name__ == "__main__":

    try:
        main()

    except requests.HTTPError as e:
        print("[ERROR] HTTP 错误:", e)
        sys.exit(1)

    except requests.RequestException as e:
        print("[ERROR] 网络请求失败:", e)
        sys.exit(1)

    except Exception as e:
        print("[ERROR]", type(e).__name__ + ":", e)
        sys.exit(1)
