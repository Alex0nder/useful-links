"""Capture card screenshots into shots/<id>.webp and set `image` in data/links.js.

Usage: python3 scripts/shots.py [--limit N] [--only id1,id2] [--retry-failed]
Resumable: links whose shots/<id>.webp already exists are skipped.
"""

import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "links.js"
SHOTS = ROOT / "shots"
FAILED = SHOTS / "_failed.json"
HEADER_END = "window.LINKS = ["
VIEWPORT = {"width": 1440, "height": 900}
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
SAVE_EVERY = 25


def load():
    text = DATA.read_text(encoding="utf-8")
    head, _, rest = text.partition(HEADER_END)
    body = rest[: rest.rindex("]")]
    return head, json.loads("[" + body + "]")


def save(head, links):
    lines = ",\n".join(json.dumps(link, ensure_ascii=False) for link in links)
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(f"{head}{HEADER_END}\n{lines}\n];\n", encoding="utf-8")
    tmp.replace(DATA)


def is_github_repo(url):
    parts = url.split("github.com/", 1)
    if len(parts) != 2 or "gist.github.com" in url:
        return False
    path = [p for p in parts[1].split("#")[0].split("?")[0].split("/") if p]
    return len(path) == 2


def to_webp(png, out, resize):
    subprocess.run(
        ["cwebp", "-quiet", "-q", "72", "-resize", *resize, str(png), "-o", str(out)],
        check=True,
    )


async def capture(context, link, tmpdir):
    page = await context.new_page()
    png = Path(tmpdir) / f"{link['id']}.png"
    out = SHOTS / f"{link['id']}.webp"
    try:
        await page.goto(link["url"], wait_until="domcontentloaded", timeout=30000)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await page.wait_for_timeout(1200)

        if is_github_repo(link["url"]):
            readme = page.locator("article.markdown-body").first
            if await readme.count():
                await readme.scroll_into_view_if_needed()
                box = await readme.bounding_box()
                scroll_y = await page.evaluate("window.scrollY")
                height = min(box["width"] * 10 / 16, 900)
                await page.screenshot(
                    path=str(png),
                    clip={"x": box["x"], "y": box["y"] + scroll_y, "width": box["width"], "height": height},
                    full_page=True,
                )
                to_webp(png, out, ["1280", "0"])
                return True

        await page.screenshot(path=str(png))
        to_webp(png, out, ["1280", "800"])
        return True
    finally:
        await page.close()
        png.unlink(missing_ok=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--favorites", action="store_true", help="Only links with type favorite")
    ap.add_argument("--group", default="", help="Only links in this group, e.g. metrics")
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    SHOTS.mkdir(exist_ok=True)
    head, links = load()
    failed = json.loads(FAILED.read_text()) if FAILED.exists() else {}
    only = set(filter(None, args.only.split(",")))

    for link in links:
        if (SHOTS / f"{link['id']}.webp").exists():
            link["image"] = f"shots/{link['id']}.webp"

    todo = [
        link for link in links
        if not (SHOTS / f"{link['id']}.webp").exists()
        and (not only or link["id"] in only)
        and (not args.favorites or "favorite" in (link.get("types") or []))
        and (not args.group or link.get("group") == args.group)
        and (args.retry_failed or link["id"] not in failed)
    ]
    if args.limit:
        todo = todo[: args.limit]
    print(f"todo {len(todo)} of {len(links)}", flush=True)

    queue = asyncio.Queue()
    for link in todo:
        queue.put_nowait(link)
    github_gate = asyncio.Semaphore(2)
    done = 0
    started = time.time()
    lock = asyncio.Lock()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        context = await browser.new_context(
            viewport=VIEWPORT, user_agent=UA, color_scheme="dark", locale="en-US"
        )
        with tempfile.TemporaryDirectory() as tmpdir:

            async def worker():
                nonlocal done
                while not queue.empty():
                    link = queue.get_nowait()
                    gate = github_gate if "github.com" in link["url"] else None
                    print(f"open {link['id']}  {link['url']}", flush=True)
                    try:
                        if gate:
                            async with gate:
                                ok = await capture(context, link, tmpdir)
                                await asyncio.sleep(1.5)
                        else:
                            ok = await capture(context, link, tmpdir)
                        if ok:
                            link["image"] = f"shots/{link['id']}.webp"
                            failed.pop(link["id"], None)
                            print(f"shot {link['id']}", flush=True)
                    except Exception as exc:
                        failed[link["id"]] = f"{type(exc).__name__}: {str(exc)[:160]}"
                        print(f"fail {link['id']}  {failed[link['id']]}", flush=True)
                    async with lock:
                        done += 1
                        if done % SAVE_EVERY == 0 or queue.empty():
                            save(head, links)
                            FAILED.write_text(json.dumps(failed, indent=1, ensure_ascii=False))
                            rate = done / max(time.time() - started, 1)
                            print(
                                f"{done}/{len(todo)} failed={len(failed)} "
                                f"eta={int((len(todo) - done) / rate / 60)}m",
                                flush=True,
                            )

            await asyncio.gather(*(worker() for _ in range(args.workers)))
        await browser.close()

    save(head, links)
    FAILED.write_text(json.dumps(failed, indent=1, ensure_ascii=False))
    print(f"finished: {sum(1 for l in links if l.get('image'))} with images, {len(failed)} failed", flush=True)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
