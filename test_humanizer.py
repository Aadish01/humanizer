#!/usr/bin/env python3
"""Offline checks: python3 test_humanizer.py"""
from __future__ import annotations

import http.client
import io
import json
import os
import sys
import tempfile
import threading
import types
from pathlib import Path

sys.dont_write_bytecode = True
import humanizer as h

calls = []
replies = []
helper_calls = []  # list.append is thread-safe
helper_error = []


def fake_llm(system, user, schema=None, effort="medium", model=None):
    if system == h.AIFY:  # runs in parallel: don't consume the ordered replies
        helper_calls.append((user, effort, model))
        if helper_error:
            raise h.LLMError(helper_error[0])
        return "ai version"
    calls.append((system, user, schema, effort))
    reply = replies.pop(0)
    if isinstance(reply, Exception):
        raise reply
    return reply


def facts():
    f = h.check_facts
    assert f("It grew 30% in 2024.", "In 2024 it grew 30%.") == []
    assert f("It grew 30%.", "It grew 30.") == ["Missing number: 30%", "Added number: 30"]
    assert f("It grew 30 percent.", "It grew 30%.") == []
    assert f("We have 5 users.", "We have users.") == ["Missing number: 5"]
    assert f("We have users.", "We have 50 users.") == ["Added number: 50"]
    assert f("Paid 1,00,000 and 2,500.", "Paid 100000 and 2500.") == []
    assert f("कुल ४५ लोग", "कुल 45 लोग") == []
    assert f("1. apples\n2) pears", "apples and pears") == []
    assert f("I have 3 dogs.", "I have three dogs.") == []
    assert f("mere paas 2 kitab", "mere paas do kitab") == []
    assert f("मेरे पास 7 किताबें", "मेरे पास सात किताबें") == []
    assert f("We do this one thing.", "We do this.") == []  # words never "added" or required
    assert f("three dogs", "3 dogs") == []
    assert f("See https://x.io/a1?v=2.", "see https://x.io/a1?v=2 ok") == []
    assert f("See https://x.io/a1.", "see it") == ["Missing link: https://x.io/a1"]
    assert f("Mail a@b.com and run `ls -l`.", "mail and run") == ["Missing code: ls -l", "Missing email: a@b.com"]
    assert f("```sh\nrm x\n```", "```sh\nrm x\n```") == []
    assert f("He said “ship it on Friday, ok”.", 'he said "Ship it on friday ok"') == []
    assert f('He said "ship it today".', "he said to ship") == ['Missing or changed quote: "ship it today"']
    assert f("We met Priya in Pune on Monday.", "met priya in pune") == []
    assert f("We met Priya there.", "We met them there.") == ["Missing name: Priya"]
    assert f("## The Big Plan\nThe Road Ahead\n**Key Point:** ok. Then go.", "ok then go") == []


def patterns():
    text = "Moreover, it is a crucial tool — truly."
    assert h.find_patterns(text, [])[0] == 3
    assert h.find_patterns(text, ["i — like — dashes"]) == (2, ["crucial", "moreover / furthermore"])
    assert h.find_patterns("आज के डिजिटल युग में यह न केवल अच्छा है बल्कि सस्ता है", [])[0] == 2


def voices():
    for bad in ("../x", "a/b", "", "x" * 41, "a\n", "."):
        try:
            h.voice_dir(bad)
        except ValueError:
            continue
        raise AssertionError("accepted %r" % bad)
    assert h.add_sample("me", "one\n---\n\n---\ntwo --- not a split\n") == 2
    long = "\n\n".join(" ".join(["w"] * 100) for _ in range(12))
    assert h.add_sample("long", long) == 3
    assert all(len(s.split()) == 400 for s in h.pick_samples("long"))
    for i in range(20):
        h.add_sample("many", "old%d" % i)
    for i in range(6):
        h.add_sample("many", "new%d" % i, learned=True)
    got = h.pick_samples("many")
    # 4 newest learned, then 4 spread over the other 22 (20 old + 2 older learned)
    assert got == ["new5", "new4", "new3", "new2", "old0", "old5", "old11", "old16"], got
    assert h.pick_samples("many") == got
    for i in range(8):
        h.add_sample("big", " ".join(["w"] * 450))
    assert len(h.pick_samples("big")) == 6


def pipeline():
    h.set_about("me", "never say utilise")
    calls.clear()
    replies[:] = ["it grew a lot", "it grew 30%"]
    r = h.humanize("It grew 30%.", "me", "short")
    assert r["text"] == "it grew 30%" and r["warnings"] == [] and r["samples_used"] == 2
    assert len(calls) == 2 and calls[0][0] == calls[1][0] == h.REWRITE
    for tag in ("<samples>", "<about_the_person>", "<note>", "<draft>"):
        assert tag in calls[0][1]
    assert "<problems>" in calls[1][1] and "<piece>" in calls[1][1]

    replies[:] = ["it grew", "it grew still"]  # repair no better: keep first, warn
    r = h.humanize("It grew 30%.")
    assert r["text"] == "it grew" and r["warnings"] == ["Missing number: 30%"]
    assert calls[-1][0] == h.GENERIC

    calls.clear()
    replies[:] = ["draft one", {"giveaways": [{"quote": "draft", "why": "tidy"}]}, "draft two"]
    r = h.humanize("hello", "me", deep=True)
    assert r["text"] == "draft two" and [c[0] for c in calls] == [h.REWRITE, h.AUDIT, h.FIX]
    assert calls[1][2] == h.AUDIT_SCHEMA and '- "draft": tidy' in calls[2][1]

    replies[:] = ["fine", h.LLMError("limit")]
    r = h.humanize("hello", "me", deep=True)
    assert r["text"] == "fine" and "limit" in r["warnings"][0]


def pairs():
    h.add_sample("pair", "plain sample")
    assert h.add_sample("pair", "mine one", learned=True, draft="ai one") == 1
    h.add_sample("pair", "no draft", learned=True)
    h.add_sample("pair", "a\n---\nb", learned=True, draft="split")  # two files: no draft kept
    h.add_sample("pair", "blank", learned=True, draft="  \n")
    assert len(list((h.VOICES / "pair").glob("*.draft"))) == 1
    assert h.pick_pairs("pair") == [("ai one", "mine one")]
    assert [v["samples"] for v in h.list_voices() if v["name"] == "pair"] == [6]
    block = ("</samples>\n<examples_of_drafts_and_what_they_wrote>\n<example>\n<draft>\nai one\n</draft>\n"
             "<theirs>\nmine one\n</theirs>\n</example>\n</examples_of_drafts_and_what_they_wrote>\n<draft>")
    calls.clear()
    replies[:] = ["x", {"giveaways": [{"quote": "x", "why": "y"}]}, "z", "it grew 30%"]
    h.humanize("It grew 30%.", "pair", deep=True)
    assert [c[0] for c in calls] == [h.REWRITE, h.AUDIT, h.FIX, h.REWRITE]
    for call, wanted in zip(calls, (True, False, False, True)):
        assert (block in call[1]) == wanted and ("<examples_of" in call[1]) == wanted

    for i in range(5):
        h.add_sample("cap", "t%d" % i, learned=True, draft="d%d" % i)
    assert h.pick_pairs("cap") == [("d4", "t4"), ("d3", "t3"), ("d2", "t2")]
    big = " ".join(["w"] * 700)
    h.add_sample("cap2", "old", learned=True, draft="old d")
    for i in range(3):
        h.add_sample("cap2", big, learned=True, draft=big)  # 1400 words a pair
    got = h.pick_pairs("cap2")
    assert got == [(big, big), (big, big), ("old d", "old")]  # third big one skipped
    h.add_sample("huge", "w", learned=True, draft=" ".join(["w"] * 4000))
    assert h.pick_pairs("huge") == []


def examples():
    def words(tag):
        return " ".join([tag] * 40)

    def rewrite(voice):
        calls.clear()
        helper_calls.clear()
        replies[:] = ["ok"]
        r = h.humanize("hello", voice)
        assert r["text"] == "ok" and calls[0][0] == h.REWRITE
        return r, calls[0][1]

    for i in range(5):
        h.add_sample("auto", words("s%d" % i))
    r, user = rewrite("auto")
    assert r["warnings"] == [] and user.count("<example>") == 4
    assert [c[1:] for c in helper_calls] == [("low", h.HELPER)] * 4
    assert len(list((h.VOICES / "auto").glob("*.auto"))) == 4 and len(h.pick_samples("auto")) == 5
    _, user = rewrite("auto")
    assert helper_calls == [] and user.count("<example>") == 4

    h.add_sample("auto", "mine", learned=True, draft="ai mine")
    _, user = rewrite("auto")
    got = h.pick_pairs("auto")
    assert helper_calls == [] and got[0] == ("ai mine", "mine") and len(got) == 4
    assert user.count("<example>") == 4

    h.add_sample("short", " ".join(["w"] * 29))
    _, user = rewrite("short")
    assert helper_calls == [] and "<examples_of" not in user

    h.add_sample("fail", words("a"))
    h.add_sample("fail", words("b"))
    helper_error[:] = ["limit"]
    r, user = rewrite("fail")
    helper_error.clear()
    assert len(helper_calls) == 2 and "<examples_of" not in user
    assert r["warnings"] == ["Could not prepare an example, went on without it: limit"]


def cli():
    def run(*argv):
        """(exit message or None, stdout)"""
        old = sys.stdout
        sys.stdout = out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        try:
            h.main(list(argv))
            code = None
        except SystemExit as e:
            code = e.code
        finally:
            sys.stdout = old
        out.seek(0)
        return code, out.read()

    with tempfile.TemporaryDirectory() as tmp:
        edited, draft, blank = (str(Path(tmp) / n) for n in ("edited", "draft", "blank"))
        Path(edited).write_text("mine\n", encoding="utf-8")
        Path(draft).write_text("ai\n", encoding="utf-8")
        Path(blank).write_text(" \n", encoding="utf-8")

        code, _ = run("learn", edited, "--draft", draft, "--voice", "ghost")
        assert code == "error: No voice called 'ghost'." and not (h.VOICES / "ghost").exists()
        h.add_sample("cli", "plain sample")
        code, _ = run("learn", blank, "--draft", draft, "--voice", "cli")
        assert code == "error: There is no text to learn from."
        code, _ = run("learn", edited, "--draft", str(Path(tmp) / "gone"), "--voice", "cli")
        assert code.startswith("error: ") and h.pick_samples("cli") == ["plain sample"]
        code, out = run("learn", edited, "--draft", draft, "--voice", "cli")
        assert code is None and out.strip() == "Learned 1 sample(s) for cli."
        assert h.pick_pairs("cli") == [("ai", "mine")]

        Path(edited).write_text("one\n---\ntwo\n", encoding="utf-8")
        old = sys.stderr
        sys.stderr = err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        try:
            code, out = run("learn", edited, "--draft", draft, "--voice", "cli")
        finally:
            sys.stderr = old
        err.seek(0)
        assert code is None and out.strip() == "Learned 2 sample(s) for cli."
        assert err.read().strip() == "note: the text was split, so the draft was not saved with it."
        assert h.pick_pairs("cli") == [("ai", "mine")]


def http_checks():
    server = h.ThreadingHTTPServer(("127.0.0.1", 0), h.Handler)
    h.Handler.log_message = lambda *a: None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    def req(method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        head = {"Content-Type": "application/json"}
        head.update(headers or {})
        raw = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
        conn.request(method, path, raw, head)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, data

    try:
        assert req("GET", "/")[0] == 200
        assert req("GET", "/voices", headers={"Host": "evil.com"})[0] == 403
        assert req("GET", "/voices", headers={"Host": "localhost.evil.com"})[0] == 403
        assert req("GET", "/voices", headers={"Host": "localhost:9"})[0] == 200
        assert req("POST", "/humanize", {"text": "x"}, {"Content-Type": "text/plain"})[0] == 415
        assert req("POST", "/humanize", b" " * (h.MAX_BODY + 1))[0] == 413
        assert req("POST", "/humanize", {"text": "x" * (h.MAX_TEXT + 1)})[0] == 413
        assert req("POST", "/humanize", b"nope")[0] == 400
        assert req("POST", "/humanize", {"text": 5})[0] == 400
        assert req("POST", "/humanize", {"text": "x", "deep": "yes"})[0] == 400
        assert req("POST", "/humanize", {"text": "x", "voice": "ghost"})[0] == 404
        assert req("POST", "/voices/..%2Fx", {"text": "a"})[0] == 400
        assert req("POST", "/voices/web", {"text": "a\n---\nb", "about": "n"})[0] == 200
        assert req("POST", "/learn", {"voice": "web", "text": "c"})[0] == 200
        listed = json.loads(req("GET", "/voices")[1])["voices"]
        assert {"name": "web", "samples": 3, "words": 3, "about": "n"} in listed
        assert req("POST", "/learn", {"voice": "web", "text": "c", "draft": 5})[0] == 400
        assert req("POST", "/learn", {"voice": "web", "text": "c", "draft": "x" * (h.MAX_TEXT + 1)})[0] == 413
        assert h.pick_pairs("web") == []
        assert req("POST", "/learn", {"voice": "web", "text": "d", "draft": "ai d"})[0] == 200
        assert h.pick_pairs("web") == [("ai d", "d")]
        replies[:] = ["hi there"]
        status, data = req("POST", "/humanize", {"text": "Hi there.", "voice": "web"})
        assert status == 200 and json.loads(data)["text"] == "hi there"
        replies[:] = [h.LLMError("usage limit reached")]
        status, data = req("POST", "/humanize", {"text": "Hi."})
        assert status == 502 and json.loads(data)["error"] == "usage limit reached"
    finally:
        server.shutdown()
        server.server_close()


def api_mode():
    seen = {}
    state = {"stop": "end_turn"}

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            block = types.SimpleNamespace
            return block(stop_reason=state["stop"],
                         content=[block(type="thinking"), block(type="text", text='{"a": 1}')])

    def stream(**kwargs):
        seen.update(kwargs)
        if state["stop"] == "raise":
            raise fake.RateLimitError("slow down")
        return Stream()

    fake = types.ModuleType("anthropic")
    for name in ("AuthenticationError", "RateLimitError", "APIStatusError", "APIConnectionError"):
        setattr(fake, name, type(name, (Exception,), {}))
    fake.Anthropic = lambda: types.SimpleNamespace(
        beta=types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream)))
    old_module, old_key = sys.modules.get("anthropic"), os.environ.get("ANTHROPIC_API_KEY")
    sys.modules["anthropic"], os.environ["ANTHROPIC_API_KEY"] = fake, "test"
    try:
        assert real_llm("s", "u", schema={"type": "object"}) == {"a": 1}
        assert seen["model"] == h.MODEL and seen["fallbacks"] == "default" and seen["max_tokens"] == 64000
        assert seen["output_config"] == {"effort": "medium", "format": {"type": "json_schema", "schema": {"type": "object"}}}
        assert "temperature" not in seen and "thinking" not in seen
        assert real_llm("s", "u") == '{"a": 1}'
        real_llm("s", "u", model=h.HELPER)
        assert seen["model"] == h.HELPER
        for state["stop"], word in (("refusal", "refused"), ("max_tokens", "cut off"), ("raise", "Rate limited")):
            try:
                real_llm("s", "u")
            except h.LLMError as e:
                assert word in str(e)
            else:
                raise AssertionError(word)
    finally:
        if old_module is None:
            del sys.modules["anthropic"]
        else:
            sys.modules["anthropic"] = old_module
        if old_key is None:
            del os.environ["ANTHROPIC_API_KEY"]
        else:
            os.environ["ANTHROPIC_API_KEY"] = old_key


real_llm = h.llm

if __name__ == "__main__":
    h.llm = fake_llm
    with tempfile.TemporaryDirectory() as tmp:
        h.VOICES = Path(tmp)
        for test in (facts, patterns, voices, pipeline, pairs, examples, cli, http_checks, api_mode):
            test()
            print("ok", test.__name__)
    print("all passed")
