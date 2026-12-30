#!/usr/bin/env python3
"""Rewrite AI-written text so it sounds like a specific person."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from prompts import AIFY, AUDIT, AUDIT_SCHEMA, FIX, GENERIC, REWRITE

HERE = Path(__file__).resolve().parent
MODEL = os.environ.get("HUMANIZER_MODEL") or "claude-opus-5-6"
HELPER = "claude-sonnet-5-6"  # small model that makes the example drafts
VOICES = Path(os.environ.get("HUMANIZER_VOICES") or HERE / "voices")
MAX_BODY = 2 * 1024 * 1024
MAX_TEXT = 100_000


class LLMError(Exception):
    pass


class NoVoice(ValueError):
    pass


# ---------- model ----------

def llm(system: str, user: str, schema: dict | None = None, effort: str = "medium",
        model: str | None = None):
    """Return the model's text, or a dict when a schema is given."""
    call = _api if os.environ.get("ANTHROPIC_API_KEY") else _cli
    return call(system, user, schema, effort, model)


def _api(system, user, schema, effort, model: str | None = None):
    try:
        import anthropic
    except ImportError:
        raise LLMError("ANTHROPIC_API_KEY is set but the SDK is missing: "
                       "`pip install anthropic` (needs Python 3.10+).")
    config = {"effort": effort}
    if schema:
        config["format"] = {"type": "json_schema", "schema": schema}
    try:
        with anthropic.Anthropic().beta.messages.stream(
            model=model or MODEL, max_tokens=64000, system=system,
            messages=[{"role": "user", "content": user}], output_config=config,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        ) as stream:
            msg = stream.get_final_message()
    except anthropic.AuthenticationError as e:
        raise LLMError("The API key was rejected: %s" % e)
    except anthropic.RateLimitError as e:
        raise LLMError("Rate limited, try again shortly: %s" % e)
    except anthropic.APIStatusError as e:
        raise LLMError("API error %s: %s" % (e.status_code, e))
    except anthropic.APIConnectionError as e:
        raise LLMError("Could not reach the API: %s" % e)
    if msg.stop_reason != "end_turn":
        why = {"refusal": "the model refused this request",
               "max_tokens": "the output hit max_tokens and was cut off",
               "schema_enforcement_failed": "the model could not match the JSON schema"}
        raise LLMError("No usable output: %s (stop_reason=%s)."
                       % (why.get(msg.stop_reason, "unexpected stop"), msg.stop_reason))
    texts = [b.text for b in msg.content if b.type == "text"]
    if not texts or not texts[-1].strip():
        raise LLMError("The model returned no text.")
    if not schema:
        return texts[-1].strip()
    try:
        return json.loads(texts[-1])
    except ValueError:
        raise LLMError("The model returned invalid JSON.")


def _cli(system, user, schema, effort, model: str | None = None):
    cmd = ["claude", "-p", "--model", model or MODEL, "--effort", effort, "--tools", "",
           "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
           "--no-session-persistence", "--system-prompt", system, "--output-format", "json"]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    try:
        with tempfile.TemporaryDirectory() as cwd:
            proc = subprocess.run(cmd, input=user, cwd=cwd, timeout=600,
                                  capture_output=True, encoding="utf-8")
    except FileNotFoundError:
        raise LLMError("No model access. Either set ANTHROPIC_API_KEY (and `pip install "
                       "anthropic`), or install Claude Code and log in with `claude`.")
    except subprocess.TimeoutExpired:
        raise LLMError("The `claude` command timed out after 10 minutes.")
    try:
        data = json.loads(proc.stdout)
        assert isinstance(data, dict)
    except (ValueError, AssertionError):
        raise LLMError("`claude` failed: %s" % (proc.stderr or proc.stdout or "no output")[:500])
    out = data.get("structured_output" if schema else "result")
    if data.get("is_error") or not out:
        raise LLMError("`claude` failed: %s" % (data.get("result") or data.get("subtype") or "no output"))
    return out if schema else out.strip()


# ---------- voices ----------

def voice_dir(name: str) -> Path:
    if not isinstance(name, str) or not re.fullmatch(r"[\w-]{1,40}", name):
        raise ValueError("Voice names are 1-40 letters, digits, _ or -.")
    return VOICES / name


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def _chunks(piece: str) -> list:
    if len(piece.split()) <= 500:
        return [piece]
    units = []
    for para in re.split(r"\n\s*\n", piece):
        if len(para.split()) > 500:
            units += re.split(r"(?<=[.!?।])\s+", para)
        else:
            units.append(para)
    out, cur, count = [], [], 0
    for unit in units:
        n = len(unit.split())
        if cur and count + n > 400:
            out.append("\n\n".join(cur))
            cur, count = [], 0
        cur.append(unit)
        count += n
    if out and count < 100:
        out[-1] += "\n\n" + "\n\n".join(cur)
    elif cur:
        out.append("\n\n".join(cur))
    return out


def add_sample(name: str, text: str, learned: bool = False, draft: str = "") -> int:
    folder = voice_dir(name)
    folder.mkdir(parents=True, exist_ok=True)
    added = []
    for piece in re.split(r"(?m)^[ \t]*---[ \t\r]*$", text):
        if not piece.strip():
            continue
        for chunk in _chunks(piece.strip()):
            stamp = time.time_ns()
            while True:
                path = folder / ("%s%020d.txt" % ("learned-" if learned else "", stamp))
                try:
                    with open(path, "x", encoding="utf-8") as f:
                        f.write(chunk.strip() + "\n")
                    break
                except FileExistsError:
                    stamp += 1
            added.append(path)
    if draft.strip() and len(added) == 1:  # a split text no longer lines up with its draft
        added[0].with_suffix(".draft").write_text(draft.strip() + "\n", encoding="utf-8", errors="replace")
    return len(added)


def set_about(name: str, about: str) -> None:
    folder = voice_dir(name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "about.md").write_text(about.strip() + "\n", encoding="utf-8")


def get_about(name: str) -> str:
    path = voice_dir(name) / "about.md"
    return _read(path) if path.is_file() else ""


def _sample_files(name: str) -> list:
    return sorted(p for p in voice_dir(name).glob("*.txt") if p.is_file())


def _chosen(name: str) -> list:
    """Newest learned first, then an even spread. No topic matching on purpose."""
    files = _sample_files(name)
    learned = [p for p in files if p.name.startswith("learned-")]
    newest = learned[::-1][:4]
    rest = [p for p in files if p not in newest]
    k = min(8 - len(newest), len(rest))
    chosen, words = [], 0
    for path in newest + [rest[i * len(rest) // k] for i in range(k)]:
        text = _read(path)
        n = len(text.split())
        if text and (not chosen or words + n <= 3000):
            chosen.append(path)
            words += n
    return chosen


def pick_samples(name: str) -> list:
    return [_read(p) for p in _chosen(name)]


def _real_pairs(name: str):
    """(pairs, words): newest (AI draft, what they saved), at most 3."""
    pairs, words = [], 0
    for path in reversed(_sample_files(name)):
        other = path.with_suffix(".draft")
        if not path.name.startswith("learned-") or not other.is_file():
            continue
        draft, text = _read(other), _read(path)
        n = len(draft.split()) + len(text.split())
        if draft and text and words + n <= 4000:
            pairs.append((draft, text))
            words += n
            if len(pairs) == 3:
                break
    return pairs, words


def _plain_samples(name: str) -> list:
    """(path, text) of chosen samples that can carry an .auto draft."""
    return [(p, t) for p, t in ((p, _read(p)) for p in _chosen(name))
            if len(t.split()) >= 30 and not p.with_suffix(".draft").is_file()]


def _auto(path: Path) -> str:
    other = path.with_suffix(".auto")
    return _read(other) if other.is_file() else ""


def make_examples(name: str) -> list:
    """Write missing <stem>.auto files (an AI version of a sample). Returns errors."""
    files = _plain_samples(name)
    need = 4 - len(_real_pairs(name)[0]) - sum(bool(_auto(p)) for p, _ in files)
    todo = [(p, t) for p, t in files if not p.with_suffix(".auto").is_file()][:max(need, 0)]

    def make(item):
        path, text = item
        try:
            draft = llm(AIFY, text, effort="low", model=HELPER)
            fd, tmp = tempfile.mkstemp(suffix=".tmp", dir=path.parent)
            with os.fdopen(fd, "w", encoding="utf-8", errors="replace") as f:
                f.write(draft.strip() + "\n")
            os.replace(tmp, path.with_suffix(".auto"))
        except (LLMError, OSError) as e:
            return str(e)

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(dict.fromkeys(e for e in pool.map(make, todo) if e))


def pick_pairs(name: str) -> list:
    """Real pairs first, then .auto ones up to 4; about 4000 words in total."""
    pairs, words = _real_pairs(name)
    for path, text in _plain_samples(name):
        if len(pairs) >= 4:
            break
        draft = _auto(path)
        n = len(draft.split()) + len(text.split())
        if draft and words + n <= 4000:
            pairs.append((draft, text))
            words += n
    return pairs


def list_voices() -> list:
    out = []
    for folder in sorted(VOICES.iterdir()) if VOICES.is_dir() else []:
        if folder.is_dir() and re.fullmatch(r"[\w-]{1,40}", folder.name):
            files = _sample_files(folder.name)
            out.append({"name": folder.name, "samples": len(files),
                        "words": sum(len(_read(p).split()) for p in files),
                        "about": get_about(folder.name)})
    return out


# ---------- fact check ----------

FENCE = re.compile(r"```[^\n`]*\n(.*?)```", re.S)
INLINE = re.compile(r"`([^`\n]+)`")
URL = re.compile(r"(?:https?://|www\.)[^\s<>\"`“”]+")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
QUOTES = [re.compile(p) for p in (r'"([^"\n]+)"', r"“([^”\n]+)”",
                                  r"(?<!\w)‘([^\n]+?)’(?!\w)", r"(?<!\w)'(\S[^'\n]*?)'(?!\w)")]
NUMBER_WORDS = {}
for _n, _words in enumerate((
        "zero shunya शून्य", "one ek एक", "two do दो", "three teen तीन", "four char chaar चार",
        "five paanch panch पांच पाँच", "six chhe chhah chah छह छे छः", "seven saat सात",
        "eight aath आठ", "nine nau नौ", "ten das दस", "eleven gyarah ग्यारह",
        "twelve barah baarah बारह")):
    for _w in _words.split():
        NUMBER_WORDS[_w] = str(_n)
NOT_NAMES = set("""january february march april may june july august september october november
december monday tuesday wednesday thursday friday saturday sunday""".split())


def _urls(text: str) -> list:
    out = []
    for u in URL.findall(text):
        while u and (u[-1] in ".,;:!?'’*_।" or (u[-1] == ")" and u.count("(") < u.count(")"))
                     or (u[-1] == "]" and u.count("[") < u.count("]"))):
            u = u[:-1]
        out.append(u)
    return out


def _prose(text: str) -> str:
    """Text without code, URLs and emails (those are checked verbatim)."""
    for pattern in (FENCE, INLINE, URL, EMAIL):
        text = pattern.sub(" ", text)
    return text


def _plain(text: str) -> str:
    kept = "".join(" " if unicodedata.category(c)[0] in "PS" else c for c in text.casefold()
                   if c not in "'’‘")
    return " %s " % " ".join(kept.split())


def _numbers(text: str):
    text = _prose(text).translate({0x0966 + i: str(i) for i in range(10)})
    text = re.sub(r"(?m)^[ \t]*\d{1,3}[.)](?=\s)", " ", text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"(?<=\d)\s*(?:%|percent\b|per cent\b|pratishat\b|प्रतिशत)", "%", text)
    digits = set(re.findall(r"\d+(?:\.\d+)?%?", text))
    tokens = re.findall(r"[a-z]+|[\u0900-\u0963]+", text.lower())
    return digits, {NUMBER_WORDS[t] for t in tokens if t in NUMBER_WORDS}


def _names(text: str) -> list:
    found = {}
    for line in _prose(text).split("\n"):
        line = re.sub(r"^\s*(?:[-*•>]|\d+[.)])\s+", "", line).strip()
        if line.startswith(("#", "**", "__")):
            continue
        long_words = [w for w in re.findall(r"[A-Za-z]+", line) if len(w) > 3]
        if len(long_words) > 1 and not line.endswith((".", "!", "?")) \
                and all(w[0].isupper() for w in long_words):
            continue  # Title Case line
        for m in re.finditer(r"\b[A-Z][A-Za-z]+", line):
            before = line[:m.start()].rstrip()
            if before and before[-1] not in ".!?:\"“‘(—–|*।" and m.group().lower() not in NOT_NAMES:
                found.setdefault(m.group().casefold(), m.group())
    return list(found.values())


def check_facts(source: str, output: str) -> list:
    problems = []
    code = [c.strip("\n") for c in FENCE.findall(source)] + INLINE.findall(FENCE.sub(" ", source))
    for label, items in (("code", code), ("link", _urls(source)), ("email", EMAIL.findall(source))):
        for item in dict.fromkeys(items):
            if item.strip() and item.rstrip(".") not in output:
                problems.append("Missing %s: %s" % (label, item))
    plain_out = _plain(output)
    bare = FENCE.sub(" ", INLINE.sub(" ", source))
    for pattern in QUOTES:
        for quote in pattern.findall(bare):
            if len(quote.split()) >= 3 and _plain(quote) not in plain_out:
                problems.append('Missing or changed quote: "%s"' % quote)
    src, src_words = _numbers(source)
    out, out_words = _numbers(output)
    problems += ["Missing number: " + n for n in sorted(src - out - out_words)]
    problems += ["Added number: " + n for n in sorted(out - src - src_words)]
    have = {w.casefold() for w in re.findall(r"[A-Za-z]+", output)}
    problems += ["Missing name: " + n for n in _names(source) if n.casefold() not in have]
    return problems


# ---------- AI patterns ----------

PATTERNS = [(label, re.compile(rx, re.I | re.M)) for label, rx in (
    ("not X but Y", r"\bnot (?:just|only|merely)\b[^.!?\n]{1,80}?\bbut\b"),
    ("delve", r"\bdelv(?:e|es|ed|ing)\b"),
    ("crucial", r"\bcrucial\b"),
    ("pivotal", r"\bpivotal\b"),
    ("landscape", r"\blandscape\b"),
    ("robust", r"\brobust\b"),
    ("seamless", r"\bseamless(?:ly)?\b"),
    ("leverage", r"\bleverag(?:e|es|ed|ing)\b"),
    ("foster", r"\bfoster(?:s|ed|ing)?\b"),
    ("underscore", r"\bunderscor(?:e|es|ed)\b"),
    ("testament", r"\btestament\b"),
    ("tapestry", r"\btapestry\b"),
    ("here's the thing", r"\bhere['’]s the thing\b"),
    ("in conclusion", r"\bin conclusion\b"),
    ("I hope this helps", r"\bi hope this helps\b"),
    ("great question", r"\bgreat question\b"),
    ("it's important to note", r"\bit(?:['’]s| is) important to note\b"),
    ("moreover / furthermore", r"\b(?:moreover|furthermore|additionally)\b"),
    ("trailing -ing clause", r",\s*(?:highlighting|ensuring|underscoring)\b"),
    ("serves as / stands as", r"\b(?:serves?|stands?) as\b"),
    ("heading", r"^#{1,6}\s"),
    ("bold", r"\*\*[^*\n]+\*\*"),
    ("emoji bullet", r"^\s*[\u2600-\u27bf\U0001f300-\U0001faff]"),
    ("em dash", r"—"),
    ("आज के डिजिटल युग में", r"आज के (?:इस )?डिजिटल (?:युग|दौर) में|aaj ke (?:is )?digital (?:yug|daur) m(?:e|ein)\b"),
    ("महत्वपूर्ण भूमिका", r"मह(?:त्व|त्त्व)पूर्ण भूमिका|mahatvapurn bhoomika|mahatvapoorna? bhumika"),
    ("न केवल ... बल्कि", r"(?:न केवल|ना केवल|न सिर्फ़?)[^।\n]{1,100}?बल्कि|\bna (?:keval|sirf)\b[^.\n]{1,100}?\bbalki\b"),
    ("निष्कर्षतः", r"निष्कर्षतः|निष्कर्ष के तौर पर|\bnishkarsh(?:atah|a)?\b"),
    ("इसके अलावा", r"इसके अ(?:लावा|तिरिक्त)|\biske (?:alawa|alava|atirikt)\b"),
)]


def find_patterns(text: str, samples: list):
    """(count, labels), ignoring habits the person's own samples show."""
    own = "\n\n".join(samples)
    hits = {label: len(rx.findall(text)) for label, rx in PATTERNS if not rx.search(own)}
    return sum(hits.values()), [label for label, n in hits.items() if n]


# ---------- pipeline ----------

def humanize(text: str, voice: str | None = None, note: str = "", deep: bool = False) -> dict:
    start = time.time()
    if not text.strip():
        raise ValueError("There is no text to rewrite.")
    samples, pairs, about = [], [], ""
    failures = []  # a later step failing must not throw away a finished rewrite
    if voice:
        if not voice_dir(voice).is_dir():
            raise NoVoice("No voice called %r." % voice)
        errors = make_examples(voice)
        if errors:
            failures.append("Could not prepare an example, went on without it: %s" % "; ".join(errors))
        samples, pairs, about = pick_samples(voice), pick_pairs(voice), get_about(voice)
    shown = "<samples>\n%s\n</samples>\n" % "\n".join(
        "<sample>\n%s\n</sample>" % s for s in samples) if samples else ""
    person = "<about_the_person>\n%s\n</about_the_person>\n" % about if about else ""
    if note.strip():
        person += "<note>\n%s\n</note>\n" % note.strip()
    examples = "<examples_of_drafts_and_what_they_wrote>\n%s\n</examples_of_drafts_and_what_they_wrote>\n" % "\n".join(
        "<example>\n<draft>\n%s\n</draft>\n<theirs>\n%s\n</theirs>\n</example>" % p
        for p in pairs) if pairs and samples else ""
    user = "%s%s%s<draft>\n%s\n</draft>" % (shown, examples, person, text)
    system = REWRITE if samples else GENERIC
    piece = llm(system, user, effort="medium")

    if deep and samples:
        try:
            found = llm(AUDIT, "%s<questioned>\n%s\n</questioned>" % (shown, piece),
                        schema=AUDIT_SCHEMA)["giveaways"]
            if found:
                findings = "\n".join('- "%s": %s' % (f["quote"], f["why"]) for f in found)
                piece = llm(FIX, "%s%s<source>\n%s\n</source>\n<piece>\n%s\n</piece>\n"
                            "<findings>\n%s\n</findings>" % (shown, person, text, piece, findings),
                            effort="medium")
        except LLMError as e:
            failures.append("Deep pass failed, showing the earlier version: %s" % e)

    problems = check_facts(text, piece)
    if problems:
        try:
            fixed = llm(system, "%s\n<piece>\n%s\n</piece>\n<problems>\nYour piece has these "
                        "factual problems against the draft. Fix only these and return the full "
                        "text.\n%s\n</problems>" % (user, piece, "\n".join("- " + p for p in problems)),
                        effort="medium")
            left = check_facts(text, fixed)
            if len(left) < len(problems):
                piece, problems = fixed, left
        except LLMError as e:
            failures.append("Repair call failed: %s" % e)

    before, _ = find_patterns(text, samples)
    after, names = find_patterns(piece, samples)
    return {"text": piece, "warnings": problems + failures, "patterns_before": before,
            "patterns_after": after, "patterns_left": names, "samples_used": len(samples),
            "seconds": round(time.time() - start, 1)}


# ---------- HTTP ----------

class HTTPError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _field(body: dict, key: str, kind=str, default=None):
    value = body.get(key)
    if value is None:
        value = default
    if not isinstance(value, kind):
        raise HTTPError(400, "Field %r is missing or has the wrong type." % key)
    return value


class Handler(BaseHTTPRequestHandler):
    timeout = 60

    def _send(self, status, data, kind="application/json"):
        raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise HTTPError(411, "Content-Length is required.")
        if length < 0:
            raise HTTPError(400, "Bad Content-Length.")
        if length > MAX_BODY:
            left = min(length, 4 * MAX_BODY)  # drain so the client can read the 413
            while left > 0:
                chunk = self.rfile.read(min(left, 65536))
                if not chunk:
                    break
                left -= len(chunk)
            raise HTTPError(413, "Request body is over 2 MB.")
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, RecursionError):
            raise HTTPError(400, "Body is not valid JSON.")
        if not isinstance(body, dict):
            raise HTTPError(400, "Body must be a JSON object.")
        return body

    def _route(self, method):
        if not re.fullmatch(r"(?:localhost|127\.0\.0\.1)(?::\d+)?", self.headers.get("Host", "")):
            raise HTTPError(403, "Only localhost requests are accepted.")
        path = self.path.split("?")[0]
        if method == "GET":
            if path == "/":
                return self._send(200, (HERE / "ui.html").read_bytes(), "text/html")
            if path == "/voices":
                return self._send(200, {"voices": list_voices()})
            raise HTTPError(404, "Not found.")
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            raise HTTPError(415, "Content-Type must be application/json.")
        body = self._body()
        if path == "/humanize":
            text = _field(body, "text")
            if len(text) > MAX_TEXT:
                raise HTTPError(413, "Text is over %d characters." % MAX_TEXT)
            return self._send(200, humanize(text, _field(body, "voice", default=""),
                                            _field(body, "note", default=""),
                                            _field(body, "deep", bool, False)))
        if path == "/learn":
            name, text = _field(body, "voice"), _field(body, "text")
            draft = _field(body, "draft", default="")
            if len(draft) > MAX_TEXT:
                raise HTTPError(413, "Draft is over %d characters." % MAX_TEXT)
            if not voice_dir(name).is_dir():
                raise NoVoice("No voice called %r." % name)
            added = add_sample(name, text, learned=True, draft=draft)
            if not added:
                raise HTTPError(400, "There is no text to learn from.")
            return self._send(200, {"added": added})
        if path.startswith("/voices/"):
            name = unquote(path[len("/voices/"):])
            voice_dir(name)
            text, about = _field(body, "text", default=""), body.get("about")
            if about is not None and not isinstance(about, str):
                raise HTTPError(400, "Field 'about' has the wrong type.")
            if not text.strip() and about is None:
                raise HTTPError(400, "Send samples or notes.")
            added = add_sample(name, text)
            if about is not None:
                set_about(name, about)
            return self._send(200, {"added": added})
        raise HTTPError(404, "Not found.")

    def _handle(self, method):
        try:
            self._route(method)
        except HTTPError as e:
            self._send(e.status, {"error": str(e)})
        except NoVoice as e:
            self._send(404, {"error": str(e)})
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except LLMError as e:
            self._send(502, {"error": str(e)})
        except Exception as e:  # last resort: still answer with JSON
            self.log_error("%r", e)
            self._send(500, {"error": "Internal error: %s" % type(e).__name__})

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")


# ---------- CLI ----------

def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve").add_argument("--port", type=int, default=8765)
    run = sub.add_parser("run")
    run.add_argument("file", nargs="?", default="-")
    run.add_argument("--voice")
    run.add_argument("--note", default="")
    run.add_argument("--deep", action="store_true")
    learn = sub.add_parser("learn")
    learn.add_argument("file", help="your edited version")
    learn.add_argument("--draft", required=True, help="the original draft")
    learn.add_argument("--voice", required=True)
    voice = sub.add_parser("voice").add_subparsers(dest="action", required=True)
    add = voice.add_parser("add")
    add.add_argument("name")
    add.add_argument("files", nargs="+")
    voice.add_parser("list")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "serve":
            server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
            print("Open http://127.0.0.1:%d  (Ctrl+C to stop)" % args.port, flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
        elif args.cmd == "run":
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            result = humanize(text, args.voice, args.note, args.deep)
            print(result["text"])
            for warning in result["warnings"]:
                print("warning: " + warning, file=sys.stderr)
        elif args.cmd == "learn":
            if not voice_dir(args.voice).is_dir():
                raise NoVoice("No voice called %r." % args.voice)
            text = Path(args.file).read_text(encoding="utf-8")
            draft = Path(args.draft).read_text(encoding="utf-8")
            added = add_sample(args.voice, text, learned=True, draft=draft)
            if not added:
                raise ValueError("There is no text to learn from.")
            print("Learned %d sample(s) for %s." % (added, args.voice))
            if added > 1 and draft.strip():
                print("note: the text was split, so the draft was not saved with it.", file=sys.stderr)
        elif args.action == "add":
            total = sum(add_sample(args.name, Path(f).read_text(encoding="utf-8")) for f in args.files)
            print("Added %d sample(s) to %s." % (total, args.name))
        else:
            for v in list_voices():
                print("%(name)s: %(samples)d samples, %(words)d words" % v)
    except (ValueError, OSError, LLMError) as e:
        sys.exit("error: %s" % e)


if __name__ == "__main__":
    main()
