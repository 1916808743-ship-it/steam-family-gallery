#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run.py — 一键完成：HAR → 本地网页

最简单的用法：
    python run.py 家庭库.har

它会自动做两件事：
    1. 从 HAR 提取游戏和封面
    2. 生成可以直接双击打开的网页
"""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="一键把 Steam 家庭库抓包变成可离线打开的网页"
    )
    parser.add_argument("har", help="HAR 抓包文件路径")
    parser.add_argument(
        "--out", default="我的游戏库", help="输出文件夹（默认：我的游戏库）"
    )
    parser.add_argument("--name", default="我的 Steam 游戏库", help="网页标题")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    har = Path(args.har).expanduser().resolve()

    if not har.exists():
        print(f"[错误] 找不到文件：{har}")
        print("       把 HAR 文件拖到本窗口再按回车，最不容易打错路径。")
        sys.exit(1)

    print("=" * 50)
    print("Steam 家庭库导出工具")
    print("=" * 50)

    # 第一步：解析
    r1 = subprocess.run(
        [sys.executable, str(here / "parse_har.py"), str(har), "--out", args.out],
        cwd=str(here),
    )
    if r1.returncode != 0:
        print("\n[失败] 解析 HAR 时出错，请按上面的提示检查。")
        sys.exit(1)

    # 第二步：生成网页
    r2 = subprocess.run(
        [sys.executable, str(here / "build_page.py"), args.out, "--name", args.name],
        cwd=str(here),
    )
    if r2.returncode != 0:
        print("\n[失败] 生成网页时出错。")
        sys.exit(1)

    print("\n" + "=" * 50)
    out = Path(args.out).resolve()
    print(f"全部完成！打开这个文件夹：{out}")
    print("双击里面的 index.html 就能看，不用联网。")


if __name__ == "__main__":
    main()
