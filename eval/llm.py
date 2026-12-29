import subprocess, json, hashlib, os, threading
HERE = os.path.dirname(os.path.abspath(__file__)); cost = [0.0]; lock = threading.Lock()
for d in ('cache', 'probe'): os.makedirs(f'{HERE}/{d}', exist_ok=True)
def llm(system, user, schema=None, model='claude-opus-5-6', effort='medium', salt=''):
    k = hashlib.sha256(json.dumps([system, user, schema, model, effort, salt]).encode()).hexdigest()[:24]; p = f'{HERE}/cache/{k}.json'
    if os.path.exists(p): return json.load(open(p))['out']
    c = ['claude','-p','--model',model,'--effort',effort,'--tools','','--setting-sources','','--strict-mcp-config','--disable-slash-commands','--no-session-persistence','--system-prompt',system,'--output-format','json']
    if schema: c += ['--json-schema', json.dumps(schema)]
    for a in range(3):
        r = subprocess.run(c, input=user, capture_output=True, text=True, timeout=400, cwd=HERE+'/probe')
        try: d = json.loads(r.stdout)
        except Exception: err = (r.stdout + r.stderr)[-400:]; continue
        out = d.get('structured_output') if schema else d.get('result')
        if d.get('is_error') or out is None: err = str(d)[:400]; continue
        with lock: cost[0] += d.get('total_cost_usd', 0)
        json.dump({'out': out, 'cost': d.get('total_cost_usd'), 'ms': d.get('duration_ms')}, open(p, 'w')); return out
    raise RuntimeError(err)
