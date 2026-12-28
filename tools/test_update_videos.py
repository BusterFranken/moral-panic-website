"""python3 tools/test_update_videos.py"""
import update_videos as u
V = lambda i, d, k="video", t="T": {"id": i, "title": t, "date": "2026-%02d" % d, "kind": k}
raw = lambda *vs: [{k: v[k] for k in ("id", "title", "date")} for v in vs]
ids = lambda vs: [v["id"] for v in vs]

old = [V("c", 3), V("b", 2), V("a", 1), V("s", 2, "short")]
here, away = lambda i: False, lambda i: True
assert ids(u.merge(old, raw(V("d", 4), V("c", 3), V("b", 2), V("a", 1)), "video", away)) == ["d", "c", "b", "a"], "a new one comes first"
assert ids(u.merge(old, raw(V("c", 3), V("a", 1)), "video", away)) == ["c", "a"], "taken offline: gone"
assert ids(u.merge(old, raw(V("b", 2), V("a", 1)), "video", here)) == ["c", "b", "a"], "an older copy of the list removes nothing"
many = raw(*[V("n%d" % i, i) for i in range(10, 25)])
assert ids(u.merge(old, many, "video", here))[-3:] == ["c", "b", "a"], "older than YouTube's 15: stays"
assert u.merge(old, raw(V("c", 3, t="New title")), "video", here)[0]["title"] == "New title"

data = {"episode": {"id": "a", "picture": "x.jpg"}, "hide": [], "videos": old}
s = u.section(data); assert s.index("Latest episode") < s.index("Latest videos") < s.index("Shorts") and "x.jpg" in s
band, rows = s.split('data-row', 1); assert 'data-video="a"' in band and all('data-video="%s"' % i in rows for i in "abcs"), "all videos are in the rows"
assert "Latest episode" in u.section(dict(data, videos=[V("new", 9)] + old)) and 'data-video="new"' not in u.section(dict(data, videos=[V("new", 9)] + old)).split("data-row")[0], "a new video never becomes the episode by itself"
assert "Latest episode" not in u.section(dict(data, episode={"id": ""}))
assert 'data-video="b"' not in u.section(dict(data, hide=["b"]))
assert "<script" not in u.section(dict(data, videos=[V("a", 1, t="<script>\"&")])), "titles are escaped"
assert u.put("1<!-- videos:start -->old<!-- videos:end -->2", "new").count("new") == 1
print("ok")
