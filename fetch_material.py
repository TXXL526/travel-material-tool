#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
旅游素材搜索下载工具
====================
输入目的地关键词（中英文均可），自动从 Pexels + Pixabay 拉取可商用
图片和视频，按「目的地/图片」「目的地/视频」自动建文件夹下载，
一次 5-10 条，剪映直接拖入即可剪辑。

零依赖，仅使用 Python 标准库。
需要先配置一个免费 API Key（二选一即可，两个都配效果最好）：
  1) Pexels   -> https://www.pexels.com/api/   免费，每月 200 次请求
  2) Pixabay  -> https://pixabay.com/api/docs/  免费，每月 100 次请求
"""

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# ---------------------------------------------------------------------------
# 配置区（也可以放到同目录下的 config.json，或通过环境变量设置）
# ---------------------------------------------------------------------------
CONFIG_FILE = Path(__file__).parent / "config.json"

DEFAULTS = {
    "pexels_api_key": "",      # 例如 "abc123..."
    "pixabay_api_key": "",     # 例如 "12345678-abc..."
    "save_dir": "素材库",       # 下载根目录
    "timeout": 30,             # 单个请求超时（秒）
    "min_width": 1280,         # 图片/视频最小宽度，保证清晰度
    "per_page": 20,            # 每个源每次请求的条数
}

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    # 环境变量优先
    for key in ("pexels_api_key", "pixabay_api_key", "save_dir"):
        env = os.environ.get(key.upper())
        if env:
            cfg[key] = env
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception as e:
            print(f"[警告] 读取 {CONFIG_FILE.name} 失败：{e}", file=sys.stderr)
    return cfg


def http_get(url: str, headers: dict, timeout: int) -> dict:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sanitize(name: str) -> str:
    """把目的地名转成安全文件夹名。"""
    bad = '<>:"/\\|?*'
    for ch in bad:
        name = name.replace(ch, "_")
    name = name.strip().strip(".")
    return name or "未命名"


def download(url: str, dest: Path, timeout: int) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        dest.write_bytes(data)
        return True
    except Exception as e:
        print(f"    [下载失败] {url[:80]}... -> {e}", file=sys.stderr)
        return False


# ------------------------------- Pexels ------------------------------------
def search_pexels(api_key: str, query: str, page: int, per_page: int,
                  timeout: int) -> list:
    """返回 Pexels 的图片和视频结果，统一成 (type, url, ext, author, page_url)。"""
    out = []
    headers = {"Authorization": api_key, "User-Agent": UA}

    # 图片
    try:
        params = urllib.parse.urlencode({"query": query, "per_page": per_page, "page": page})
        data = http_get(f"https://api.pexels.com/v1/search?{params}", headers, timeout)
        for p in data.get("photos", []):
            src = (p.get("src") or {}).get("original") or (p.get("src") or {}).get("large2x")
            if src:
                out.append({
                    "type": "图片",
                    "url": src,
                    "ext": ".jpg",
                    "author": (p.get("photographer") or "unknown"),
                    "page_url": p.get("url", ""),
                })
    except Exception as e:
        print(f"  [Pexels 图片] 失败：{e}", file=sys.stderr)

    # 视频
    try:
        params = urllib.parse.urlencode({"query": query, "per_page": per_page, "page": page})
        data = http_get(f"https://api.pexels.com/videos/search?{params}", headers, timeout)
        for v in data.get("videos", []):
            files = v.get("video_files") or []
            # 优先选 HD，其次 SD，取第一个非空的链接
            chosen = None
            for prefer in ("hd", "sd"):
                for f in files:
                    if f.get("quality") == prefer and f.get("link"):
                        chosen = f["link"]
                        break
                if chosen:
                    break
            if not chosen and files:
                chosen = files[0].get("link")
            if chosen:
                out.append({
                    "type": "视频",
                    "url": chosen,
                    "ext": ".mp4",
                    "author": (v.get("user") or {}).get("name", "unknown"),
                    "page_url": v.get("url", ""),
                })
    except Exception as e:
        print(f"  [Pexels 视频] 失败：{e}", file=sys.stderr)

    return out


# ------------------------------- Pixabay -----------------------------------
def search_pixabay(api_key: str, query: str, page: int, per_page: int,
                   timeout: int, min_width: int) -> list:
    out = []
    # 图片
    try:
        params = urllib.parse.urlencode({
            "key": api_key, "q": query, "image_type": "photo",
            "per_page": per_page, "page": page, "min_width": min_width,
            "safesearch": "true",
        })
        data = http_get(f"https://pixabay.com/api/?{params}", {}, timeout)
        for h in data.get("hits", []):
            if h.get("largeImageURL"):
                out.append({
                    "type": "图片",
                    "url": h["largeImageURL"],
                    "ext": ".jpg",
                    "author": h.get("user", "unknown"),
                    "page_url": h.get("pageURL", ""),
                })
    except Exception as e:
        print(f"  [Pixabay 图片] 失败：{e}", file=sys.stderr)

    # 视频
    try:
        params = urllib.parse.urlencode({
            "key": api_key, "q": query, "video_type": "film",
            "per_page": per_page, "page": page, "min_width": min_width,
            "safesearch": "true",
        })
        data = http_get(f"https://pixabay.com/api/videos/?{params}", {}, timeout)
        for h in data.get("hits", []):
            videos = h.get("videos") or {}
            best = videos.get("large") or videos.get("medium") or videos.get("small")
            if best and best.get("url"):
                out.append({
                    "type": "视频",
                    "url": best["url"],
                    "ext": ".mp4",
                    "author": h.get("user", "unknown"),
                    "page_url": h.get("pageURL", ""),
                })
    except Exception as e:
        print(f"  [Pixabay 视频] 失败：{e}", file=sys.stderr)

    return out


# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="旅游素材搜索下载工具（Pexels + Pixabay 可商用素材）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例：
  python3 fetch_material.py 巴厘岛
  python3 fetch_material.py 巴厘岛 -n 8 --type 图片
  python3 fetch_material.py 瑞士雪山 -n 10 --source pixabay
  python3 fetch_material.py 京都 -n 5 --type 视频 --page 2
        """,
    )
    parser.add_argument("query", help="目的地/关键词（中英文均可）")
    parser.add_argument("-n", "--number", type=int, default=8,
                        help="要下载的素材总条数，默认 8（建议 5-10）")
    parser.add_argument("--type", choices=["图片", "视频", "全部"], default="全部",
                        help="素材类型，默认全部")
    parser.add_argument("--source", choices=["pexels", "pixabay", "全部"], default="全部",
                        help="素材来源，默认全部")
    parser.add_argument("--page", type=int, default=1, help="翻页，默认第 1 页")
    parser.add_argument("--dry-run", action="store_true",
                        help="只列出搜索到的素材链接，不下载")
    args = parser.parse_args()

    cfg = load_config()

    if not cfg.get("pexels_api_key") and not cfg.get("pixabay_api_key"):
        print("❌ 还没配置 API Key。请任选一个免费源：", file=sys.stderr)
        print("   Pexels : https://www.pexels.com/api/", file=sys.stderr)
        print("   Pixabay: https://pixabay.com/api/docs/", file=sys.stderr)
        print("   拿到 Key 后，编辑本目录下的 config.json 填入即可。", file=sys.stderr)
        sys.exit(1)

    timeout = int(cfg.get("timeout", 30))
    per_page = int(cfg.get("per_page", 20))
    min_width = int(cfg.get("min_width", 1280))

    use_pexels = (args.source in ("pexels", "全部")) and bool(cfg.get("pexels_api_key"))
    use_pixabay = (args.source in ("pixabay", "全部")) and bool(cfg.get("pixabay_api_key"))

    if not use_pexels and not use_pixabay:
        print("❌ 指定来源没有可用的 API Key。", file=sys.stderr)
        sys.exit(1)

    print(f"🔍 正在搜索「{args.query}」的 {args.type} 素材 ...")

    results = []
    if use_pexels:
        results += search_pexels(cfg["pexels_api_key"], args.query, args.page,
                                 per_page, timeout)
    if use_pixabay:
        results += search_pixabay(cfg["pixabay_api_key"], args.query, args.page,
                                  per_page, timeout, min_width)

    # 类型过滤
    if args.type != "全部":
        results = [r for r in results if r["type"] == args.type]

    if not results:
        print("😕 没有搜到结果。换个关键词试试（比如去掉地名，用「海滩」「雪山」「古镇」这类词）。")
        return

    # 取前 N 条
    results = results[: args.number]
    print(f"✅ 共找到 {len(results)} 条：\n")

    if args.dry_run:
        for i, r in enumerate(results, 1):
            print(f"  {i:>2}. [{r['type']}] {r['author']}  {r['url']}")
            print(f"     来源页: {r['page_url']}")
        return

    # 建目录并下载
    base = Path(cfg["save_dir"]).expanduser()
    name = sanitize(args.query)
    img_dir = base / name / "图片"
    vid_dir = base / name / "视频"
    img_dir.mkdir(parents=True, exist_ok=True)
    vid_dir.mkdir(parents=True, exist_ok=True)

    ok = 0
    for i, r in enumerate(results, 1):
        folder = img_dir if r["type"] == "图片" else vid_dir
        fname = f"{i:02d}_{sanitize(args.query)}{r['ext']}"
        dest = folder / fname
        print(f"  [{i}/{len(results)}] 下载{r['type']} -> {dest.relative_to(base)}")
        if download(r["url"], dest, timeout):
            ok += 1
        time.sleep(0.2)  # 稍作停顿，避免请求过快

    print(f"\n🎉 完成！成功下载 {ok}/{len(results)} 条。")
    print(f"   图片目录：{img_dir}")
    print(f"   视频目录：{vid_dir}")
    print(f"\n   剪映里直接拖入即可。建议在成片简介/视频里标注素材来源（Pexels/Pixabay 均支持免费商用）。")


if __name__ == "__main__":
    main()
