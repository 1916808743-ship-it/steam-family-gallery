#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parse_har.py — 从浏览器抓包(HAR)里提取 Steam 家庭库的游戏列表和封面图。

原理：
  你在浏览器打开家庭库、点"查看全部"、滑到底之后，浏览器其实已经把所有
  游戏的「名字 / AppID / 封面图」都下载过了，只是这些东西都记录在了 HAR 里。
  本脚本不联网，只把 HAR 里这些数据"抠"出来。

用法：
  python parse_har.py 家庭库.har
  python parse_har.py 家庭库.har --out 我的结果

输出：
  games.json      游戏列表（appid / name）
  covers/         封面图（以 appid.jpg 命名）
"""

import argparse
import base64
import json
import os
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# 1. 从任意 JSON 数据里找出 "appid + name" 的游戏对象
# ---------------------------------------------------------------------------
# Steam 的接口返回结构大致是：
#   {"response": {"apps": [
#       {"appid": 10, "name": "Counter-Strike", "img_icon_hash": "...", ...},
#       ...
#   ]}}
# 但不同版本的字段名可能略有差异，所以这里用"宽进严出"的递归策略：
# 只要一个字典里同时有类似 appid 的键和类似 name 的键，就认定是游戏。

APPID_KEYS = ("appid", "app_id", "appId", "appID", "id")
NAME_KEYS = ("name", "title", "app_name", "game_name", "appname")


def looks_like_appid(value):
    """判断一个值是否像 Steam AppID（纯数字，通常 2~9 位）。"""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        return False
    value = value.strip()
    return value.isdigit() and 1 <= len(value) <= 9


def collect_games(obj, found, depth=0):
    """递归遍历任意 JSON 对象，把找到的游戏塞进 found[appid] = name。"""
    if depth > 40:  # 防御过深嵌套
        return

    if isinstance(obj, dict):
        appid = None
        name = None

        # 先找 appid
        for key in APPID_KEYS:
            if key in obj and looks_like_appid(obj[key]):
                appid = str(obj[key]).strip()
                break

        # 再找游戏名
        if appid:
            for key in NAME_KEYS:
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    name = val.strip()
                    break

        # 只有两个都找到才算一个游戏，避免误抓
        if appid and name:
            # 去重：名字更长的通常更准确（比如带副标题）
            if appid not in found or len(name) > len(found[appid]):
                found[appid] = name

        # 继续往里层找
        for value in obj.values():
            collect_games(value, found, depth + 1)

    elif isinstance(obj, list):
        for item in obj:
            collect_games(item, found, depth + 1)


# ---------------------------------------------------------------------------
# 2. 从 HAR 的每一条响应里提取 JSON 文本
# ---------------------------------------------------------------------------
def iter_response_texts(har):
    """产出 HAR 中所有响应体文本（JSON / HTML / 纯文本）。"""
    entries = har.get("log", {}).get("entries", [])
    for entry in entries:
        try:
            content = entry.get("response", {}).get("content", {})
            text = content.get("text")
            if text and isinstance(text, str):
                # HAR 里二进制会被 base64 编码并带 data: 前缀，跳过
                if text.startswith("data:"):
                    continue
                yield text
        except (KeyError, TypeError):
            continue


def games_from_json_text(text, found):
    """尝试把一段文本当 JSON 解析，然后收集游戏。"""
    text = text.strip()
    if not text or text[0] not in ("{", "["):
        return
    try:
        data = json.loads(text)
    except (ValueError, json.JSONDecodeError):
        return
    collect_games(data, found)


def games_from_regex(text, found):
    """
    有些页面把数据嵌在 HTML 里（不是纯 JSON），用正则兜底。
    匹配形如 {"appid":123,"name":"xxx"} 或 "appid":123,..."name":"xxx"
    """
    # 同一对象内 appid 在前、name 在后（最常见）
    pattern_a = re.compile(
        r'["\']?appid["\']?\s*:\s*(\d{1,9})'
        r'.{0,300}?'
        r'["\']?name["\']?\s*:\s*["\']([^"\']{1,200})["\']',
        re.IGNORECASE | re.DOTALL,
    )
    # name 在前、appid 在后
    pattern_b = re.compile(
        r'["\']?name["\']?\s*:\s*["\']([^"\']{1,200})["\']'
        r'.{0,300}?'
        r'["\']?appid["\']?\s*:\s*(\d{1,9})',
        re.IGNORECASE | re.DOTALL,
    )
    for m in pattern_a.finditer(text):
        appid, name = m.group(1), m.group(2).strip()
        if appid not in found or len(name) > len(found[appid]):
            found[appid] = name
    for m in pattern_b.finditer(text):
        name, appid = m.group(1).strip(), m.group(2)
        if appid not in found or len(name) > len(found[appid]):
            found[appid] = name


# ---------------------------------------------------------------------------
# 3. 从 HAR 里提取封面图
# ---------------------------------------------------------------------------
# Steam 封面图 URL 形如：
#   https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/2358720/library_600x900.jpg
#   https://cdn.akamai.steamstatic.com/steam/apps/2358720/header.jpg
# 从 URL 里抓 /apps/<数字>/ 即可得到 appid。

COVER_URL_RE = re.compile(r"/apps/(\d{1,9})/", re.IGNORECASE)
IMAGE_MIME_RE = re.compile(r"^image/", re.IGNORECASE)


def decode_har_body(content):
    """把 HAR 响应体解成 bytes。HAR 里二进制是 base64 字符串。"""
    text = content.get("text")
    if not text:
        return None

    # 带 data:image/jpeg;base64,xxxx 前缀的形式
    if text.startswith("data:") and "," in text:
        text = text.split(",", 1)[1]

    try:
        return base64.b64decode(text, validate=False)
    except (ValueError, TypeError):
        return None


def is_real_image(data):
    """
    通过文件头（magic number）判断是不是真图片。
    比"文件大小 > N 字节"可靠得多——后者会误伤小图，也拦不住 HTML 伪装。
    """
    if not data or len(data) < 8:
        return False
    if data[:3] == b"\xff\xd8\xff":       # JPEG
        return True
    if data[:8] == b"\x89PNG\r\n\x1a\n":  # PNG
        return True
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":  # WebP
        return True
    if data[:6] in (b"GIF87a", b"GIF89a"):  # GIF
        return True
    return False


def collect_covers(har, covers_dir):
    """
    把所有封面图写到 covers_dir/<appid>.jpg，返回 {appid: 文件名}。
    优先保留大图（library_600x900 之类），因为同样的 appid 可能出现多次。
    """
    covers_dir.mkdir(parents=True, exist_ok=True)
    covers = {}          # appid -> (字节数, 文件名)
    entries = har.get("log", {}).get("entries", [])

    for entry in entries:
        try:
            request = entry.get("request", {})
            url = request.get("url", "")
            content = entry.get("response", {}).get("content", {})
            mime = content.get("mimeType", "")

            # 必须是图片响应，或 URL 明显指向 steam 图片 CDN
            is_image = bool(IMAGE_MIME_RE.match(mime)) or "steamstatic.com" in url
            if not is_image:
                continue

            m = COVER_URL_RE.search(url)
            if not m:
                continue
            appid = m.group(1)

            data = decode_har_body(content)
            if not is_real_image(data):  # 用文件头判断，不靠大小猜
                continue

            # 大图优先：文件名里带 library_600x900 / library_ 的优先
            is_large = "library_" in url.lower()
            rank = (1 if is_large else 0, len(data))

            if appid not in covers or rank > covers[appid][0]:
                filename = f"{appid}.jpg"
                (covers_dir / filename).write_bytes(data)
                covers[appid] = (rank, filename)

        except (OSError, KeyError, TypeError, ValueError):
            continue

    # 返回简化结构 {appid: filename}
    return {appid: info[1] for appid, info in covers.items()}


# ---------------------------------------------------------------------------
# 4. 主流程
# ---------------------------------------------------------------------------
def parse_har(har_path, out_dir):
    har_path = Path(har_path).expanduser().resolve()
    out_dir = Path(out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if not har_path.exists():
        print(f"[错误] 找不到 HAR 文件：{har_path}")
        sys.exit(1)

    print(f"[1/3] 正在读取 HAR：{har_path.name}")
    try:
        with har_path.open("r", encoding="utf-8", errors="ignore") as f:
            har = json.load(f)
    except json.JSONDecodeError as exc:
        print(f"[错误] HAR 不是合法 JSON：{exc}")
        sys.exit(1)

    print("[2/3] 正在提取游戏列表…")
    found = {}
    for text in iter_response_texts(har):
        games_from_json_text(text, found)
        games_from_regex(text, found)

    # 过滤明显不合理的结果（比如 id=753 的 Steam 客户端内部项）
    found = {k: v for k, v in found.items()
             if k not in {"0", "753"} and len(v) >= 1}

    print(f"       找到 {len(found)} 个游戏")
    if not found:
        print("[警告] 没有提取到游戏。请确认抓包时已点「查看全部」并滚动到最底部。")

    print("[3/3] 正在提取封面图…")
    covers = collect_covers(har, out_dir / "covers")
    print(f"       找到 {len(covers)} 张封面")

    # 保存游戏列表
    games = [
        {
            "appid": appid,
            "name": name,
            "cover": covers.get(appid, ""),  # 空字符串表示没抓到封面
        }
        for appid, name in sorted(
            found.items(), key=lambda kv: kv[1].lower()
        )
    ]
    games_file = out_dir / "games.json"
    games_file.write_text(
        json.dumps(games, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    missing = len(games) - len(covers)
    print(f"\n[完成] 已输出到：{out_dir}")
    print(f"       - games.json（{len(games)} 个游戏）")
    print(f"       - covers/（{len(covers)} 张封面）")
    if missing:
        print(f"       - 有 {missing} 个游戏没抓到封面，网页里会显示占位图")
    print(f"       - 下一步：python build_page.py {out_dir}")

    return games_file


def main():
    parser = argparse.ArgumentParser(
        description="从 Steam 家庭库的 HAR 抓包里提取游戏列表和封面"
    )
    parser.add_argument("har", help="HAR 文件路径")
    parser.add_argument(
        "--out", default="我的游戏库", help="输出目录（默认：我的游戏库）"
    )
    args = parser.parse_args()
    parse_har(args.har, args.out)


if __name__ == "__main__":
    main()
