"""python3 tools/test_update_videos.py"""
import update_videos as u
V = lambda i, d, k="episode", t="T": {"id": i, "title": t, "date": "2026-%02d" % d, "kind": k}
raw = lambda *vs: [{k: v[k] for k in ("id", "title", "date")} for v in vs]
ids = lambda vs: [v["id"] for v in vs]

old = [V("c", 3), V("b", 2), V("a", 1), V("s", 2, "short")]
assert ids(u.merge(old, raw(V("d", 4), V("c", 3), V("b", 2), V("a", 1)), "episode")) == ["d", "c", "b", "a"], "a new one comes first"
assert ids(u.merge(old, raw(V("c", 3), V("a", 1)), "episode")) == ["c", "a"], "taken offline: gone"
many = raw(*[V("n%d" % i, i) for i in range(10, 25)])
assert ids(u.merge(old, many, "episode"))[-3:] == ["c", "b", "a"], "older than YouTube's 15: stays"
assert u.merge(old, raw(V("c", 3, t="New title")), "episode")[0]["title"] == "New title"

data = {"featured": "", "hide": [], "videos": old}
s = u.section(data); assert "Latest episode" in s and s.index('data-video="c"') < s.index('data-video="b"')
s = u.section(dict(data, featured="a")); assert "Featured" in s and s.index('data-video="a"') < s.index('data-video="c"') and s.count('data-video="a"') == 1
s = u.section(dict(data, featured="s")); assert "stage--short" in s
assert 'data-video="b"' not in u.section(dict(data, hide=["b"]))
assert "<script" not in u.section(dict(data, videos=[V("x", 1, t="<script>\"&")])), "titles are escaped"
assert u.put("1<!-- videos:start -->old<!-- videos:end -->2", "new").count("new") == 1
print("ok")
