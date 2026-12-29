import sys, duckdb, json, re, random
random.seed(7)
q = duckdb.connect(); f = sys.argv[1]
rows = q.sql(f"""select id, text from '{f}' where age>=23 and length(text) between 800 and 3200""").fetchall()
by = {}
for i, t in rows:
    t = re.sub(r'\burlLink\b', '', t); t = re.sub(r'&nbsp;?', ' ', t); t = re.sub(r'[ \t]+', ' ', t).strip(); w = len(t.split())
    if 150 <= w <= 500 and sum(c.isascii() for c in t)/len(t) > .98: by.setdefault(i, []).append(t)
elig = {i: list(dict.fromkeys(p)) for i, p in by.items() if len(set(p)) >= 20}
ids = sorted(elig); random.shuffle(ids); out = {}
for i in ids[:60]:
    p = elig[i]; random.shuffle(p); out[str(i)] = p[:16]
json.dump(out, open('authors.json', 'w')); print(len(elig), 'eligible;', len(out), 'kept', list(out)[:3], list(out)[16:19])
