
import json
from pathlib import Path

import requests

# ==============================
# KARDS API
# ==============================

HOST = "https://kards.live.1939api.com"

SESSION_URL = f"{HOST}/session"
STORE_URL = f"{HOST}/store/v2/"

API_KEY = "1939-kards-5dcda429f:Kards 1.62.28752.launcher"

USER_AGENT = (
    "kards/++UE5+Release-5.6-Fork-CL-0 "
    "(http-eventloop) Windows/10.0.26300.1.256.64bit"
)

# ==============================
# 文件位置
# ==============================

BASE_DIR = Path(__file__).resolve().parent

PAYLOAD_FILE = BASE_DIR / "session_payload.json"
OUTPUT_FILE = BASE_DIR / "store_v2.json"

# ==============================
# 请求头
# ==============================

HEADERS = {
    "X-Api-Key": API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": USER_AGENT,
}


def main():

    print("=" * 40)
    print("       KARDS 商店采集器")
    print("=" * 40)

    # 1. 检查登录文件
    if not PAYLOAD_FILE.exists():
        print("[ERROR] 找不到 session_payload.json")
        return

    try:
        with PAYLOAD_FILE.open("r", encoding="utf-8") as f:
            payload = json.load(f)

    except Exception as e:
        print(f"[ERROR] 登录数据读取失败：{e}")
        return

    session = requests.Session()

    # 2. 申请 JWT
    print("\n[1/3] 正在申请 JWT...")

    try:
        response = session.post(
            SESSION_URL,
            json=payload,
            headers=HEADERS,
            timeout=30
        )

        print(f"[INFO] HTTP 状态码：{response.status_code}")

        if response.status_code != 200:
            print("[ERROR] JWT 获取失败")
            print(response.text[:500])
            return

        result = response.json()
        jwt = result.get("jwt")

        if not jwt:
            print("[ERROR] 响应中没有 JWT")
            print("返回字段：", list(result.keys()))
            return

        print("[OK] JWT 获取成功")

    except (requests.RequestException, ValueError) as e:
        print(f"[ERROR] 登录请求失败：{e}")
        return

    # 3. 获取商店数据
    print("\n[2/3] 正在获取商店数据...")

    store_headers = {
        **HEADERS,
        "Authorization": f"JWT {jwt}",
    }

    try:
        response = session.get(
            STORE_URL,
            headers=store_headers,
            timeout=30
        )

        print(f"[INFO] HTTP 状态码：{response.status_code}")

        if response.status_code != 200:
            print("[ERROR] 商店获取失败")
            print(response.text[:500])
            return

        store_data = response.json()

    except (requests.RequestException, ValueError) as e:
        print(f"[ERROR] 商店请求失败：{e}")
        return

    # 4. 保存 JSON
    print("\n[3/3] 正在保存 JSON...")

    try:
        with OUTPUT_FILE.open("w", encoding="utf-8") as f:
            json.dump(
                store_data,
                f,
                ensure_ascii=False,
                indent=2
            )

        print("[SUCCESS] 商店数据保存成功！")
        print(f"[INFO] 文件位置：{OUTPUT_FILE}")
        print(f"[INFO] 文件大小：{OUTPUT_FILE.stat().st_size} bytes")

    except OSError as e:
        print(f"[ERROR] 文件保存失败：{e}")

    print("\n采集任务结束。")


if __name__ == "__main__":
    main()
