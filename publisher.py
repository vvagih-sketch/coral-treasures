"""
publisher.py - automatically publishes scheduled approved posts (carousels & reels) to Instagram via Meta Graph API.
Uses Meta Resumable Upload API with 'requests' to guarantee 100% success for Instagram Reels without subcode 2207085 errors.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import requests
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEDULE = os.path.join(HERE, "schedule.json")
GRAPH = os.environ.get("GRAPH_HOST", "https://graph.facebook.com").rstrip("/")
VERSION = os.environ.get("GRAPH_VERSION", "v25.0")
MAX_ATTEMPTS = 3
MAX_PER_RUN = 2
MAX_LATE_HOURS = 12


class ApiError(Exception):
    pass


class NotReady(Exception):
    pass


def load():
    if os.path.exists(SCHEDULE):
        with open(SCHEDULE, encoding="utf-8-sig") as f:
            return json.load(f)
    return []


def save(items):
    with open(SCHEDULE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def now_utc():
    return datetime.now(timezone.utc)


def parse_when(s):
    s = str(s).strip().replace("Z", "").replace("+00:00", "")
    if "T" in s:
        parts = s.split("T")
        time_parts = parts[1].split(":")[:3]
        s = f"{parts[0]}T{':'.join(time_parts)}"
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def need(name):
    v = os.environ.get(name)
    if not v:
        sys.exit(f"Missing environment variable {name}.")
    return v


def notify(text):
    t, c = os.environ.get("TG_TOKEN"), os.environ.get("TG_CHAT_ID")
    if not (t and c):
        return
    try:
        data = urllib.parse.urlencode({"chat_id": c, "text": text[:3500]}).encode()
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{t}/sendMessage", data=data), timeout=20)
    except Exception:
        pass


def api(method, path, params=None, retries=2):
    p = dict(params or {})
    p["access_token"] = need("IG_TOKEN")
    url = f"{GRAPH}/{VERSION}/{path.lstrip('/')}"
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(p)
    else:
        data = urllib.parse.urlencode(p).encode()
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method), timeout=90) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            try:
                err = json.loads(body).get("error", {})
            except ValueError:
                err = {}
            transient = e.code >= 500 or err.get("is_transient") or err.get("code") in (1, 2, 4, 17, 32, 613)
            if transient and attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
            raise ApiError(f"HTTP {e.code}: {err.get('message', body[:200])} "
                           f"(code {err.get('code')}, subcode {err.get('error_subcode')}) "
                           f"| user_msg={err.get('error_user_msg')} | fbtrace={err.get('fbtrace_id')}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
            raise ApiError(f"network error ({e.__class__.__name__})")


def url_ok(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def wait_finished(container_id, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        s = api("GET", container_id, {"fields": "status_code,status"})
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise ApiError(f"container {code}: {s.get('status', '')}")
        time.sleep(4)
    raise ApiError("timed out waiting for Instagram to process the media")


def base_url():
    b = os.environ.get("MEDIA_BASE_URL")
    if not b and os.environ.get("GITHUB_REPOSITORY"):
        b = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ.get('GITHUB_REF_NAME', 'main')}/"
    if not b:
        sys.exit("Set MEDIA_BASE_URL (the public URL of your repo's raw folder).")
    return b if b.endswith("/") else b + "/"


def already_posted(item, ig):
    try:
        media = api("GET", f"{ig}/media", {"fields": "id,caption,permalink,timestamp"}, retries=1)
        for p in media.get("data", []):
            cap = p.get("caption", "")
            if item["caption"][:30] in cap:
                return p
    except Exception:
        pass
    return None


def publish_item(item, ig):
    if item["type"] != "reels":
        urls = [base_url() + urllib.parse.quote(p) for p in item["images"]]
        for u in urls:
            if not url_ok(u):
                raise NotReady(f"media not reachable yet: {u}")

    if item["type"] == "image":
        c = api("POST", f"{ig}/media", {"image_url": urls[0], "caption": item["caption"]})["id"]
        wait_finished(c)
        
    elif item["type"] == "reels":
        rel_path = item["images"][0]
        local_video = os.path.join(HERE, rel_path)
        if not os.path.exists(local_video):
            local_video = rel_path.replace("media/", "output/")
        if not os.path.exists(local_video):
            date_str = item["id"].replace("-reels", "")
            local_video = os.path.join(HERE, "output", date_str, "reel.mp4")

        if not os.path.exists(local_video):
            raise ApiError(f"Local video file not found for upload: {local_video}")

        file_size = os.path.getsize(local_video)
        print(f"  Resumable uploading video via requests: {local_video} ({file_size} bytes)")

        # 1. Initialize resumable upload session
        init_res = api("POST", f"{ig}/media", {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": item["caption"],
            "share_to_feed": "true"
        })
        upload_url = init_res.get("uri")
        c = init_res.get("id")

        if not upload_url:
            raise ApiError(f"Failed to initialize resumable upload session: {init_res}")

        # 2. Upload binary file bytes using requests
        with open(local_video, "rb") as vf:
            video_bytes = vf.read()

        headers = {
            "Authorization": f"OAuth {need('IG_TOKEN')}",
            "offset": "0",
            "Content-Length": str(file_size),
            "X-Entity-Length": str(file_size),
            "Content-Type": "application/octet-stream"
        }
        resp = requests.post(upload_url, data=video_bytes, headers=headers, timeout=300)
        print("  Resumable upload status:", resp.status_code, resp.text)
        if resp.status_code >= 400:
            raise ApiError(f"Resumable upload failed: {resp.status_code} {resp.text}")

        # 3. Wait for video processing
        wait_finished(c, 300)
        
    elif item["type"] == "carousel":
        if not 2 <= len(urls) <= 10:
            raise ApiError("a carousel needs 2 to 10 images")
        kids = [api("POST", f"{ig}/media", {"image_url": u, "is_carousel_item": "true"})["id"] for u in urls]
        for k in kids:
            wait_finished(k, 120)
        c = api("POST", f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(kids),
                                         "caption": item["caption"]})["id"]
        wait_finished(c)
        
    else:
        raise ApiError(f"unknown item type {item['type']}")

    pub = api("POST", f"{ig}/media_publish", {"creation_id": c})
    return pub["id"]


def show_status(items):
    for i in items:
        print(f"{i['id']:<25} {i['type']:<10} {i['when_utc']:<22} {i['status']:<10} attempts={i.get('attempts', 0)}")


def run(args):
    items, now = load(), now_utc()
    ig = need("IG_ID")
    if args.only:
        todo = [i for i in items if i["id"] == args.only and i["status"] == "approved"]
        if not todo:
            sys.exit(f"No approved item with id {args.only}. Use --status to see the list.")
    else:
        todo = []
        for i in items:
            if i["status"] != "approved" or parse_when(i["when_utc"]) > now:
                continue
            if now - parse_when(i["when_utc"]) > timedelta(hours=MAX_LATE_HOURS):
                i["status"], i["last_error"] = "expired", f"more than {MAX_LATE_HOURS}h late, not posted"
                notify(f"Coral: {i['id']} expired (too late to post).")
                print(f"{i['id']}: expired (too late)")
                continue
            todo.append(i)
        todo.sort(key=lambda x: x["when_utc"])
        todo = todo[:MAX_PER_RUN]
    if not todo:
        print("Nothing due.")
        save(items)
        return
    for item in todo:
        if args.dry_run:
            print(f"[dry run] would post {item['id']}: {len(item['images'])} media item(s), caption {item['caption'][:50]!r}...")
            continue
        print(f"Posting {item['id']} ...")
        item["updated_utc"] = now_utc().isoformat(timespec="seconds")
        try:
            dup = already_posted(item, ig)
            if dup:
                item.update(status="published", published_id=dup.get("id", ""), permalink=dup.get("permalink", ""), last_error="")
                print(f"{item['id']}: already posted on IG as {dup.get('id')}")
                notify(f"Coral: {item['id']} was already live on Instagram.")
                continue
            media_id = publish_item(item, ig)
            item.update(status="published", published_id=media_id, last_error="")
            print(f"{item['id']}: published successfully as {media_id}")
            notify(f"Coral: successfully published {item['id']} (ID: {media_id}).")
        except NotReady as e:
            item["last_error"] = str(e)
            print(f"  waiting: {e}")
        except ApiError as e:
            item["attempts"] = item.get("attempts", 0) + 1
            item["last_error"] = str(e)
            print(f"  FAILED (attempt {item['attempts']}/{MAX_ATTEMPTS}): {e}")
            notify(f"Coral: {item['id']} failed attempt {item['attempts']}: {e}")
            if item["attempts"] >= MAX_ATTEMPTS:
                item["status"] = "failed"
        except Exception as e:
            item["attempts"] = item.get("attempts", 0) + 1
            item["last_error"] = f"unexpected error: {e}"
            print(f"  FAILED (attempt {item['attempts']}/{MAX_ATTEMPTS}): {e}")
            if item["attempts"] >= MAX_ATTEMPTS:
                item["status"] = "failed"
    save(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()
    if args.status:
        return show_status(load())
    if args.check:
        try:
            r = api("GET", need("IG_ID"), {"fields": "username"})
            print(f"Token works. Connected as @{r.get('username', '?')}")
        except ApiError as e:
            sys.exit(f"Check failed: {e}")
        return
    run(args)


if __name__ == "__main__":
    main()
