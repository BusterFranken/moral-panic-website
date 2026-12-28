#!/usr/bin/env python3
"""Puts the newest YouTube videos into index.html, between the "videos" marks.

An episode is one of the big ones (Buster decides which); everything else is a video or a short.
videos.json keeps every video found so far. Settings in it, changed by hand:
  "episode": the one in the black band: id, and optionally title and picture ("" = YouTube's own)
  "hide":    ids that must not be on the website
Runs every hour on GitHub. By hand: python3 tools/update_videos.py  (add --offline to skip YouTube)
"""
import html, json, pathlib, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHANNEL = "5E6KeUaUudm9AaLXvTpW4g"                       # the channel id without "UC"
LISTS = {"video": "UULF" + CHANNEL, "short": "UUSH" + CHANNEL}   # YouTube's own lists: full videos, shorts
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
SHOW = {"video": 24, "short": 24}


def fetch(list_id):
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            with urllib.request.urlopen("https://www.youtube.com/feeds/videos.xml?playlist_id=" + list_id, timeout=20) as r:
                return parse(r.read())
        except Exception as e:
            print("YouTube gave no list:", e)
    return None


def parse(xml):
    return [{"id": e.findtext("yt:videoId", None, NS), "title": e.findtext("a:title", "", NS).strip(), "date": e.findtext("a:published", "", NS)}
            for e in ET.fromstring(xml).findall("a:entry", NS)]


def gone(video_id):
    """True only when YouTube says this video was removed or made private. No answer means: not gone."""
    try:
        urllib.request.urlopen("https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=" + video_id, timeout=20).close()
    except urllib.error.HTTPError as e:
        return e.code in (400, 401, 403, 404)
    except Exception:
        pass
    return False


def merge(old, new, kind, gone=gone):
    """New titles win. A video that is missing from the list stays, unless YouTube says it is gone:
    the list stops at 15, and GitHub sometimes gets an older copy without the newest video."""
    ids = {v["id"] for v in new}
    keep = [v for v in old if v["kind"] == kind and v["id"] not in ids and not gone(v["id"])]
    return sorted([dict(v, kind=kind) for v in new] + keep, key=lambda v: v["date"], reverse=True)


def link(v, inner, cls=""):
    e, short = html.escape, v["kind"] == "short"
    url = "https://www.youtube.com/" + ("shorts/" if short else "watch?v=") + v["id"]
    return '<a class="video%s%s" href="%s" data-video="%s" data-title="%s" rel="noopener">%s</a>' % (" video--short" if short else "", cls, e(url), e(v["id"]), e(v["title"]), inner)


def card(v):
    short = v["kind"] == "short"
    img = "https://i.ytimg.com/vi/%s/%s.jpg" % (html.escape(v["id"]), "oardefault" if short else "hq720")
    return link(v, '<span class="video__frame"><img src="%s" alt="" %s loading="lazy"><span class="video__play" aria-hidden="true"></span></span><span class="video__title">%s</span>'
                % (img, 'width="1080" height="1920"' if short else 'width="1280" height="720"', html.escape(v["title"])))


def section(data):
    e, ep = html.escape, data["episode"]
    vs = [v for v in data["videos"] if v["id"] not in data["hide"]]
    top = next((v for v in vs if v["id"] == ep["id"]), None)
    out = []
    if top:
        picture = ep.get("picture") or "https://i.ytimg.com/vi/%s/maxresdefault.jpg" % top["id"]
        out.append('    <div class="band">' + link(top, '<span class="band__text"><span class="band__kicker">Latest episode</span><span class="band__name">%s</span><span class="band__go">Watch now</span></span><span class="band__picture"><img src="%s" alt="" loading="lazy"></span>'
                   % (e(ep.get("title") or top["title"]), e(picture)), " band__link") + "</div>")
    for kind, title in (("video", "Latest videos"), ("short", "Shorts")):
        row = [v for v in vs if v["kind"] == kind][:SHOW[kind]]
        if row:
            out.append('    <div class="row" data-row>\n      <div class="row__head"><h2 class="row__title" id="row-%s">%s</h2><div class="row__move" hidden><button type="button" data-move="-1" aria-label="%s: back">←</button><button type="button" data-move="1" aria-label="%s: further">→</button></div></div>' % (kind, title, title, title))
            out.append('      <ul class="row__list row__list--%s" aria-labelledby="row-%s">\n%s\n      </ul>\n    </div>' % (kind, kind, "\n".join("        <li>%s</li>" % card(v) for v in row)))
    return "\n".join(out)


def put(page, inner):
    a, b = "<!-- videos:start -->", "<!-- videos:end -->"
    if page.count(a) != 1 or page.count(b) != 1:
        sys.exit("The videos marks in index.html are missing")
    return page[:page.index(a) + len(a)] + "\n" + inner + "\n    " + page[page.index(b):]


def main():
    f, p = ROOT / "videos.json", ROOT / "index.html"
    data = json.loads(f.read_text("utf-8")) if f.exists() else {"episode": {"id": ""}, "hide": [], "videos": []}
    if "--offline" not in sys.argv:
        videos = []
        for kind, list_id in LISTS.items():
            new = fetch(list_id)
            if not new:                                  # a hiccup at YouTube never empties the website
                print("Kept the old list of", kind)
                videos += [v for v in data["videos"] if v["kind"] == kind]
            else:
                videos += merge(data["videos"], new, kind)
        data["videos"] = videos
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    p.write_text(put(p.read_text("utf-8"), section(data)), "utf-8")
    print(len([v for v in data["videos"] if v["kind"] == "video"]), "videos,", len([v for v in data["videos"] if v["kind"] == "short"]), "shorts")


if __name__ == "__main__":
    main()
