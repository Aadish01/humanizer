import json, sys, os, tempfile, threading, importlib.util
from concurrent.futures import ThreadPoolExecutor
os.environ['HUMANIZER_VOICES'] = tempfile.mkdtemp(); sys.dont_write_bytecode = True
from llm import llm, cost
def load(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), f'{n}.py')); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
P = load('prompts'); H = load('humanizer'); L = threading.local()
def cached(system, user, schema=None, effort='medium', model=None): return llm(system, user, schema, model=model or H.MODEL, effort=effort, salt=getattr(L, 'salt', ''))
H.llm = cached
A = json.load(open('authors.json')); R = json.load(open('final.json')); ids = list(R)
for i in ids:
    for v in ('v', 'old'):
        for t in A[i][:8]: H.add_sample(v + i, t)
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda i: H.make_examples('v' + i), ids))
print('auto files', sum(len(list((H.VOICES / ('v' + i)).glob('*.auto'))) for i in ids), 'examples per voice', {len(H.pick_pairs('v' + i)) for i in ids}, flush=True)
real = H.make_examples; H.make_examples = lambda n: [] if n.startswith('old') else real(n)
def run(a):
    c, i = a; L.salt = {'new_b': 'b', 'new_c': 'c', 'new_d': 'd'}.get(c, '')
    r = H.humanize(R[i]['ai'], ('old' if c == 'old' else 'v') + i, deep=c == 'deep'); return c, i, r['text'], r['warnings'], r['patterns_after']
C = ('old', 'new', 'deep', 'new_b', 'new_c', 'new_d'); W = {c: [] for c in C}
with ThreadPoolExecutor(14) as ex:
    for c, i, t, w, p in ex.map(run, [(c, i) for c in C for i in ids]): R[i][c] = t; W[c].append(w)
json.dump(R, open('final.json', 'w'))
for c in C: print(c, 'texts with warning left', sum(map(bool, W[c])), '/', len(ids), [x for w in W[c] for x in w][:4])
f = [H.check_facts(R[i]['ai'], R[i]['rival']) for i in ids]; print('rival', sum(map(bool, f)), [x for w in f for x in w][:6]); print('cost', round(cost[0], 2))
