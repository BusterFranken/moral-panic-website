#!/usr/bin/env python3
"""Puts the newest YouTube videos into index.html, between the "videos" marks.

videos.json keeps every video found so far. Two settings in it can be changed by hand:
  "featured": id of the video in the big player ("" = always the newest episode)
  "hide":     ids that must not be on the website
Runs every hour on GitHub. By hand: python3 tools/update_videos.py  (add --offline to skip YouTube)
"""
import html, json, pathlib, sys, time, urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHANNEL = "5E6KeUaUudm9AaLXvTpW4g"                       # the channel id without "UC"
LISTS = {"episode": "UULF" + CHANNEL, "short": "UUSH" + CHANNEL}   # YouTube's own lists: full videos, shorts
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
SHOW = {"episode": 12, "short": 15}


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


def merge(old, new, kind):
    """New titles win, older videos that YouTube's list no longer shows (it stops at 15) stay.
    A video that is missing between newer and older ones was taken offline, so it goes."""
    ids = {v["id"] for v in new}
    oldest = min((v["date"] for v in new), default="")
    full = len(new) >= 15
    keep = [v for v in old if v["kind"] == kind and v["id"] not in ids and full and v["date"] < oldest]
    return sorted([dict(v, kind=kind) for v in new] + keep, key=lambda v: v["date"], reverse=True)


def card(v, big=False):
    e, short = html.escape, v["kind"] == "short"
    url = "https://www.youtube.com/" + ("shorts/" if short else "watch?v=") + v["id"]
    img = "https://i.ytimg.com/vi/%s/%s.jpg" % (v["id"], "oardefault" if short else "maxresdefault" if big else "hq720")
    size = 'width="1080" height="1920"' if short else 'width="1280" height="720"'
    return ('<a class="video%s" href="%s" data-video="%s" rel="noopener"><span class="video__frame"><img src="%s" alt="" %s%s><span class="video__play" aria-hidden="true"></span></span>'
            '<span class="video__title">%s</span></a>') % (" video--short" if short else "", e(url), e(v["id"]), e(img), size, "" if big else ' loading="lazy"', e(v["title"]))


def section(data):
    vs = [v for v in data["videos"] if v["id"] not in data["hide"]]
    eps = [v for v in vs if v["kind"] == "episode"]
    shorts = [v for v in vs if v["kind"] == "short"][:SHOW["short"]]
    top = next((v for v in vs if v["id"] == data["featured"]), eps[0] if eps else None)
    rest = [v for v in eps if v is not top][:SHOW["episode"]]
    out = []
    if top:
        out.append('    <h2 class="section-title">%s</h2>' % ("Latest episode" if eps and top is eps[0] else "Featured"))
        out.append('    <div class="stage%s" data-stage>%s</div>' % (" stage--short" if top["kind"] == "short" else "", card(top, True)))
    for name, title, row in (("episodes", "More episodes", rest), ("shorts", "Shorts", shorts)):
        if row:
            out.append('    <div class="row" data-row>\n      <div class="row__head"><h3 class="row__title" id="row-%s">%s</h3><div class="row__move" hidden><button type="button" data-move="-1" aria-label="%s: back">←</button><button type="button" data-move="1" aria-label="%s: further">→</button></div></div>' % (name, title, title, title))
            out.append('      <ul class="row__list" aria-labelledby="row-%s">\n%s\n      </ul>\n    </div>' % (name, "\n".join("        <li>%s</li>" % card(v) for v in row)))
    return "\n".join(out)


def put(page, inner):
    a, b = "<!-- videos:start -->", "<!-- videos:end -->"
    if page.count(a) != 1 or page.count(b) != 1:
        sys.exit("The videos marks in index.html are missing")
    return page[:page.index(a) + len(a)] + "\n" + inner + "\n    " + page[page.index(b):]


def main():
    f, p = ROOT / "videos.json", ROOT / "index.html"
    data = json.loads(f.read_text("utf-8")) if f.exists() else {"featured": "", "hide": [], "videos": []}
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
    print(len([v for v in data["videos"] if v["kind"] == "episode"]), "episodes,", len([v for v in data["videos"] if v["kind"] == "short"]), "shorts")


if __name__ == "__main__":
    main()
