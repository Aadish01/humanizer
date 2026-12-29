# eval

The scripts behind the comparison with blader/humanizer in the main README.

They make real Claude calls, so running them costs usage. Run them from inside `eval/`, in this order.

```bash
mkdir -p data rival
curl -L -o data/blogs0.parquet "https://huggingface.co/api/datasets/tasksource/blog_authorship_corpus/parquet/default/train/0.parquet"
curl -L -o rival/blader.md https://raw.githubusercontent.com/blader/humanizer/main/SKILL.md  # we used 5.0.2; main may be newer
uv run --no-project --with duckdb python make_authors.py data/blogs0.parquet
python3 base.py
python3 final.py  # writes final.json
```

Conditions in `final.json`: `human`, `ai`, `rival` (blader/humanizer), `old` (without automatic examples), `new` (Normal), `deep` (Deep).

```bash
# says-AI counts; also run with claude-sonnet-5-6
python3 single.py final.json human,ai,rival,new,deep claude-opus-5-6
python3 judge.py final.json new:rival,deep:rival,new:human,deep:human claude-opus-5-6
python3 fact.py final.json rival,new,deep
# detectors: tmr, also desk. detect.py uses Apple 'mps'
uv run --no-project --python 3.12 --with torch --with transformers --with sentencepiece --with protobuf --with accelerate python detect.py tmr final.json:human,ai,rival,new,deep
```

Results vary a little between runs. The blog texts are not included in the repo.
