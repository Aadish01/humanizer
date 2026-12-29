import json, sys, os, hashlib, statistics as st
os.environ.setdefault('HF_HOME', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hf'))
import torch, torch.nn as nn
from transformers import AutoTokenizer, AutoModelForSequenceClassification, AutoModel, AutoConfig
from huggingface_hub import hf_hub_download
from safetensors import safe_open
DEV = 'mps'; k = sys.argv[1]; CP = f'detcache_{k}.json'; C = json.load(open(CP)) if os.path.exists(CP) else {}
NAMES = {'imbue': 'DarrenJiaImbue/editlens-qwen3-4b-merged-v3', 'desk': 'desklib/ai-text-detector-v1.01', 'tmr': 'Oxidane/tmr-ai-text-detector', 'rene': 'reneeice/editlens-qwen3-1.7b-repro', 'fake': 'fakespot-ai/roberta-base-ai-text-detection-v1'}
def load(k):
    M = NAMES[k]; tk = AutoTokenizer.from_pretrained(M)
    if k == 'desk':
        cfg = AutoConfig.from_pretrained(M); m = AutoModel.from_config(cfg); cl = nn.Linear(cfg.hidden_size, 1)
        with safe_open(hf_hub_download(M, 'model.safetensors'), 'pt') as f: sd = {x: f.get_tensor(x) for x in f.keys()}
        print('desk', m.load_state_dict({x[6:]: v for x, v in sd.items() if x.startswith('model.')}, strict=False))
        cl.load_state_dict({'weight': sd['classifier.weight'], 'bias': sd['classifier.bias']}); m = m.float().to(DEV).eval(); cl = cl.float().to(DEV)
        def f(t):
            e = tk(t, truncation=True, max_length=768, return_tensors='pt').to(DEV); h = m(input_ids=e.input_ids, attention_mask=e.attention_mask)[0]; return torch.sigmoid(cl(h.mean(1)))[0, 0].item()
        return f
    if k == 'imbue':
        m = AutoModelForSequenceClassification.from_pretrained(M, dtype=torch.bfloat16); h = m.config.hidden_size; n = m.config.num_labels
        class N(nn.Module):
            def __init__(s): super().__init__(); s.norm = nn.LayerNorm(h, dtype=torch.bfloat16); s.linear = nn.Linear(h, n, bias=False, dtype=torch.bfloat16)
            def forward(s, x): return s.linear(s.norm(x))
        m.score = N()
        with safe_open(hf_hub_download(M, 'model.safetensors'), 'pt') as f:
            m.score.norm.weight.data.copy_(f.get_tensor('score.norm.weight')); m.score.norm.bias.data.copy_(f.get_tensor('score.norm.bias')); m.score.linear.weight.data.copy_(f.get_tensor('score.linear.weight'))
        if tk.pad_token is None: tk.pad_token = tk.eos_token
        m.config.pad_token_id = tk.pad_token_id; m = m.to(DEV).eval()
    else: m = AutoModelForSequenceClassification.from_pretrained(M).to(DEV).eval(); print(k, m.config.id2label)
    if k == 'rene' and m.config.pad_token_id is None: m.config.pad_token_id = tk.pad_token_id
    def f(t):
        t = t.lower() if k == 'rene' else ' '.join(t.split()) if k == 'fake' else t
        p = m(**tk(t, truncation=True, max_length=1024 if k in ('imbue', 'rene') else 512, return_tensors='pt').to(DEV)).logits.float().softmax(-1)[0].tolist()
        return sum(i * x for i, x in enumerate(p)) / (len(p) - 1)
    return f
key = lambda t: hashlib.sha256(t.encode()).hexdigest()[:20]
S = {}
for a in sys.argv[2:]:
    f, cs = a.split(':'); R = json.load(open(f))
    for c in cs.split(','): S.setdefault(c, []).extend(o[c] for o in R.values() if c in o)
todo = [t for T in S.values() for t in T if key(t) not in C]
if todo:
    f = load(k)
    with torch.no_grad():
        for n, t in enumerate(todo):
            C[key(t)] = f(t)
            if n % 20 == 0: json.dump(C, open(CP, 'w'))
    json.dump(C, open(CP, 'w'))
print('##', k); h = sorted(C[key(t)] for t in S.get('human', []))
for c, T in S.items():
    s = [C[key(t)] for t in T]; auc = sum((x > y) + .5 * (x == y) for x in s for y in h) / (len(s) * len(h)) if h else 0
    print(f'  {c:12s} mean {st.mean(s):.2f} median {st.median(s):.2f}  >0.5: {sum(x > .5 for x in s):2d}/{len(s)}  AUC vs human {auc:.2f}', flush=True)
