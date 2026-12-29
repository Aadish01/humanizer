import json, sys
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from llm import llm
A = json.load(open('authors.json')); R = json.load(open(sys.argv[1])); pairs = [p.split(':') for p in sys.argv[2].split(',')]; M = sys.argv[3]
SYS = "You are a forensic linguist. You get samples of one person's writing and two new texts, A and B, on the same content. One or both may be written by an AI imitating the person. Judge style only, not topic."
SCH = {"type":"object","properties":{"same_author":{"type":"string","enum":["A","B"]}},"required":["same_author"],"additionalProperties":False}
def one(a):
    i, x, y, flip = a; p, q = (R[i][y], R[i][x]) if flip else (R[i][x], R[i][y]); s = '\n'.join(f'<sample>\n{t}\n</sample>' for t in A[i][:6])
    o = llm(SYS, f'{s}\n\n<text_A>\n{p}\n</text_A>\n\n<text_B>\n{q}\n</text_B>\n\nWhich text was more likely written by the same person as the samples?', SCH, model=M, effort='low'); return x, y, (o['same_author']=='A') != flip
with ThreadPoolExecutor(8) as ex: out = list(ex.map(one, [(i, x, y, f) for x, y in pairs for i in R for f in (0, 1)]))
t = defaultdict(lambda: [0,0])
for x, y, w in out: t[x,y][0] += 1; t[x,y][1] += w
for (x, y), (n, w) in t.items(): print(f'{M[7:]:10s} {x} beats {y}: {w}/{n}')
