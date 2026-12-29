import json, sys
from concurrent.futures import ThreadPoolExecutor
from llm import llm
R = json.load(open(sys.argv[1])); conds = sys.argv[2].split(',')
SYS = "You compare a rewrite with its source draft. The rewrite was told to drop the draft's title, framing, reactions, jokes, morals and sign-off, and to change wording and order; none of that is an error. List only real factual errors: a concrete fact, number, name, event, condition or stated opinion that was changed or contradicted; a concrete fact invented in the rewrite; or a concrete event or fact from the draft that is missing. Empty lists are fine."
L = {"type":"array","items":{"type":"string"}}; SCH = {"type":"object","properties":{"changed":L,"invented":L,"missing":L},"required":["changed","invented","missing"],"additionalProperties":False}
def one(a): c, i = a; return c, i, llm(SYS, f"<source>\n{R[i]['ai']}\n</source>\n<rewrite>\n{R[i][c]}\n</rewrite>", SCH, model='claude-opus-5-6', effort='medium')
with ThreadPoolExecutor(8) as ex: out = list(ex.map(one, [(c, i) for c in conds for i in R]))
json.dump(out, open('facts_out.json', 'w'))
for c in conds:
    o = [x[2] for x in out if x[0]==c]; print(f'{c:8s} texts with changed/invented {sum(bool(x["changed"] or x["invented"]) for x in o)}/{len(o)} | changed {sum(len(x["changed"]) for x in o)} invented {sum(len(x["invented"]) for x in o)} missing {sum(len(x["missing"]) for x in o)}')
