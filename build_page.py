#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_page.py — 把解析出的游戏列表生成一个可离线打开的本地网页。

特点：
  - 零依赖：只用一个 HTML 文件 + covers 文件夹，双击即可打开
  - 无联网：不引用任何外部脚本、字体、图片
  - 基础功能：搜索游戏、按名称排序、显示封面

用法：
  python build_page.py 我的结果
  python build_page.py 我的结果 --name "我们家的游戏库"
"""

import argparse
import html
import json
import sys
from pathlib import Path


PAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 0;
    font-family: "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
    background: #faf9f7; color: #333;
  }
  header {
    position: sticky; top: 0; z-index: 10;
    background: rgba(250,249,247,.96); backdrop-filter: blur(8px);
    border-bottom: 1px solid #ece9e4;
    padding: 18px 20px 14px; text-align: center;
  }
  h1 { margin: 0 0 4px; font-size: 24px; color: #2b2b2b; }
  .sub { font-size: 13px; color: #888; margin-bottom: 14px; }
  .toolbar {
    display: flex; gap: 10px; justify-content: center;
    flex-wrap: wrap; max-width: 560px; margin: 0 auto;
  }
  #q {
    flex: 1; min-width: 200px; padding: 11px 18px;
    border: 1px solid #ddd; border-radius: 99px;
    font-size: 15px; outline: none; background: #fff;
  }
  #q:focus { border-color: #ff8fb8; box-shadow: 0 0 0 3px rgba(255,143,184,.15); }
  button {
    padding: 11px 18px; border: 1px solid #ddd; border-radius: 99px;
    background: #fff; cursor: pointer; font-size: 14px; color: #555;
  }
  button:hover { border-color: #ff8fb8; color: #ff6d9d; }
  main { padding: 20px; max-width: 1400px; margin: 0 auto; }
  .count { text-align: center; color: #999; font-size: 13px; margin-bottom: 16px; }
  .grid {
    display: grid; gap: 16px;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  }
  .card {
    background: #fff; border-radius: 12px; overflow: hidden;
    box-shadow: 0 2px 10px rgba(0,0,0,.06); text-decoration: none;
    color: inherit; display: block; transition: transform .2s, box-shadow .2s;
  }
  .card:hover { transform: translateY(-4px); box-shadow: 0 8px 20px rgba(0,0,0,.12); }
  .card img {
    width: 100%; aspect-ratio: 3/4; object-fit: cover;
    display: block; background: #eee;
  }
  .card .ph {
    width: 100%; aspect-ratio: 3/4; display: flex;
    align-items: center; justify-content: center;
    background: linear-gradient(135deg,#f0eefb,#fef0f4); color: #aaa; font-size: 36px;
  }
  .card .info { padding: 10px 12px 12px; }
  .card .name {
    font-size: 13px; font-weight: 600; line-height: 1.4;
    min-height: 36px; word-break: break-word;
  }
  .card .id { font-size: 11px; color: #aaa; margin-top: 4px; }
  .empty { text-align: center; color: #999; padding: 60px 20px; font-size: 15px; }
  footer { text-align: center; color: #bbb; font-size: 12px; padding: 30px 20px 40px; }
</style>
</head>
<body>
<header>
  <h1>🎮 __TITLE__</h1>
  <div class="sub">共 __COUNT__ 款游戏 · 离线可用</div>
  <div class="toolbar">
    <input id="q" type="text" placeholder="搜索游戏名或 AppID…" autocomplete="off">
    <button id="sortBtn" title="切换排序">🔤 按名称排序</button>
  </div>
</header>
<main>
  <div class="count" id="count"></div>
  <div class="grid" id="grid"></div>
  <footer>由 Steam 家庭库导出工具生成 · 数据来自你自己的浏览器抓包</footer>
</main>
<script>
const GAMES = __DATA__;
let sortByName = true;
const q = document.getElementById('q');
const grid = document.getElementById('grid');
const countEl = document.getElementById('count');

function esc(s) {
  return (s || '').replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
}

function render() {
  const kw = q.value.trim().toLowerCase();
  let list = GAMES.filter(g =>
    !kw || g.name.toLowerCase().includes(kw) || g.appid.includes(kw)
  );
  list = list.slice().sort((a, b) => {
    if (sortByName) return a.name.localeCompare(b.name, 'zh-CN');
    return Number(a.appid) - Number(b.appid);
  });

  countEl.textContent = kw ? `找到 ${list.length} 个结果` : `共 ${list.length} 款游戏`;

  if (!list.length) {
    grid.innerHTML = '<div class="empty" style="grid-column:1/-1">没有找到匹配的游戏</div>';
    return;
  }

  grid.innerHTML = list.map(g => {
    const img = g.cover
      ? `<img src="covers/${encodeURIComponent(g.cover)}" loading="lazy" alt="${esc(g.name)}">`
      : `<div class="ph">🎮</div>`;
    return `<a class="card" href="https://store.steampowered.com/app/${esc(g.appid)}/"
              target="_blank" rel="noopener noreferrer">
              ${img}
              <div class="info">
                <div class="name">${esc(g.name)}</div>
                <div class="id">#${esc(g.appid)}</div>
              </div>
            </a>`;
  }).join('');
}

q.addEventListener('input', render);
document.getElementById('sortBtn').addEventListener('click', e => {
  sortByName = !sortByName;
  e.target.textContent = sortByName ? '🔤 按名称排序' : '🔢 按 AppID 排序';
  render();
});
render();
</script>
</body>
</html>
"""


def build_page(result_dir, title):
    result_dir = Path(result_dir).expanduser().resolve()
    games_file = result_dir / "games.json"

    if not games_file.exists():
        print(f"[错误] 找不到 {games_file}")
        print("       请先运行：python parse_har.py 你的抓包.har")
        sys.exit(1)

    games = json.loads(games_file.read_text(encoding="utf-8"))
    print(f"[1/2] 读取到 {len(games)} 个游戏")

    # 只保留真实存在的封面，避免图片裂开
    for g in games:
        if g.get("cover") and not (result_dir / "covers" / g["cover"]).exists():
            g["cover"] = ""

    data_json = json.dumps(games, ensure_ascii=False).replace("</", "<\\/")
    page = (PAGE_TEMPLATE
            .replace("__TITLE__", html.escape(title))
            .replace("__COUNT__", str(len(games)))
            .replace("__DATA__", data_json))

    index = result_dir / "index.html"
    index.write_text(page, encoding="utf-8")
    print(f"[2/2] 网页已生成：{index}")
    print(f"\n[完成] 双击 {index} 就能在浏览器打开，无需联网。")
    print("       分享时把整个文件夹压缩发出去（index.html + covers/ 要在一起）。")


def main():
    parser = argparse.ArgumentParser(description="生成可离线打开的本地游戏库网页")
    parser.add_argument("dir", help="parse_har.py 输出的目录")
    parser.add_argument("--name", default="我的 Steam 游戏库", help="网页标题")
    args = parser.parse_args()
    build_page(args.dir, args.name)


if __name__ == "__main__":
    main()
