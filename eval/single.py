import json, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
from llm import llm, cost
A = json.load(open('authors.json')); R = json.load(open(sys.argv[1])); conds = sys.argv[2].split(','); M = sys.argv[3]
SYS = "You are a forensic linguist doing authorship verification. You get samples of one person's writing and one questioned text. It may be by that person, by someone else, or by an AI imitating them. Judge style only, not topic."
SCH = {"type":"object","properties":{"same_person":{"type":"integer","description":"0-100: probability that the person who wrote the samples also wrote this text themselves"},"ai":{"type":"integer","description":"0-100: probability that an AI wrote this text"}},"required":["same_person","ai"],"additionalProperties":False}
def one(a):
    c, i = a; o = llm(SYS, '\n'.join(f'<sample>\n{t}\n</sample>' for t in A[i][:6]) + f'\n\n<questioned>\n{R[i][c]}\n</questioned>', SCH, model=M, effort='low'); return c, o['same_person'], o['ai']
with ThreadPoolExecutor(8) as ex: out = list(ex.map(one, [(c, i) for c in conds for i in R]))
for c in conds:
    s = [x[1] for x in out if x[0]==c]; a = [x[2] for x in out if x[0]==c]
    print(f'{M[7:]:10s} {c:8s} same-person mean {st.mean(s):5.1f} | >=50%: {sum(x>=50 for x in s)}/{len(s)} | "AI" mean {st.mean(a):5.1f} | says AI: {sum(x>50 for x in a)}/{len(a)}')
