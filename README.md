# Humanizer

Rewrites AI-written text so it sounds like **you**, using samples of your own writing.

Runs on your computer with a small web page, a command line and an HTTP API.
No dependencies beyond Python 3.9+ if you have Claude Code.

It is tuned to sound like the person. It does **not** promise to beat AI detectors; see
[Results](#results) and [Alternatives](#alternatives).

## Start

```sh
git clone https://github.com/Aadish01/humanizer.git
cd humanizer
python3 humanizer.py serve          # then open http://127.0.0.1:8765
```

The tool needs access to a Claude model, one of:

- **Claude Code login** (default): uses the `claude` command. For your own use only.
- **API key**: set `ANTHROPIC_API_KEY` and `pip install anthropic` (needs Python 3.10+).
  Required if you serve other people.

## Use

In the page: add a voice under "Your voice", paste text on the left, press Humanize.

From the terminal:

```sh
python3 humanizer.py voice add me post1.txt post2.txt
python3 humanizer.py voice list
python3 humanizer.py run draft.txt --voice me --note "shorter" --deep
```

Over HTTP:

```sh
curl -s http://127.0.0.1:8765/humanize -H 'Content-Type: application/json' \
  -d '{"text":"Your AI draft here.","voice":"me","note":"","deep":false}'
```

## How it works

1. **Learn from your samples.** The first time, it makes an AI version of up to 4 of your samples
   (30+ words each). The model then sees pairs: how an AI says it, and how you said it.
2. **Rewrite.** Your samples, those pairs, your notes and the draft go to the model, which keeps
   the content and drops the AI's framing, wording and order.
3. **Deep (optional).** A second pass looks for whatever still gives the text away and reworks it.
4. **Check facts.** Numbers, names, links, quotes and code are compared with the draft. If something
   is missing or added, it asks for one repair, then warns you about anything left.
5. **Learn from your edits.** Edit the result and save it. Your real edits are used before the
   automatic pairs.

## Results

Tested on 16 English bloggers the tool had not been tuned on, with 8 samples each. Every method
rewrote the same 16 AI drafts. The numbers show how many of the 16 texts were called AI
(lower is better):

| | Real person | AI draft | [blader/humanizer](https://github.com/blader/humanizer) | **This tool, Normal** | **This tool, Deep** |
|---|---|---|---|---|---|
| [TMR detector](https://huggingface.co/Oxidane/tmr-ai-text-detector) | 1 | 16 | 16 | **3** | **4** |
| [Desklib detector](https://huggingface.co/desklib/ai-text-detector-v1.01) | 0 | 8 | 2 | **2** | **0** |
| Claude Sonnet 5.6 as judge | 0 | 16 | 13 | **0** | **0** |
| Claude Opus 5.6 as judge | 0 | 16 | 16 | **7** | **7** |

Side by side, asking which text the person more likely wrote (16 texts, each judged twice with
the order swapped):

| | Wins | Judge |
|---|---|---|
| Normal against blader/humanizer | 32 of 32 | Sonnet 5.6 |
| Deep against blader/humanizer | 32 of 32 | Opus 5.6 |
| Deep against Normal | 24 of 32 and 23 of 32 | Sonnet 5.6 and Opus 5.6 |
| Normal against the person's real text | 1 of 32 | Sonnet 5.6 |
| Deep against the person's real text | 0 of 32 | Opus 5.6 |

An AI fact checker found no changed or invented facts in any method's 16 texts. Normal left out
one fact; Deep and blader/humanizer left out none.

What this does not show:

- The test is small, uses old blog posts, and has no human judges. This tool's prompts were tuned
  with Sonnet as the judge, on other writers.
- blader/humanizer 5.0.2 was run as a plain prompt on Claude Opus 5.6 with the same samples, not
  inside an agent. Its authors say it is
  [not built to bypass detectors](https://github.com/blader/humanizer#readme).
- Commercial detectors such as Pangram and GPTZero were not tested. Expect them to do better.
- Newer Claude models put a [statistical watermark](https://www.anthropic.com/news/claude-text-watermark)
  in their text. This tool does not remove it.
- Hindi works, but noticeably worse than English.

## Alternatives

| | This tool | [blader/humanizer](https://github.com/blader/humanizer) | [harshaneel/humanize](https://github.com/harshaneel/humanize) |
|---|---|---|---|
| What it is | Web page, command line, HTTP API | Skill for AI agents | Skill for AI agents |
| Your writing samples | Saved once, reused every time | Pasted with the request | Pasted with the request |
| Learns from your saved edits | Yes | Not documented | Not documented |
| Fact check | Code compares the texts, then one repair | The model checks its own work | Instructions tell the model to keep the facts |
| Tested here | Yes | Yes | No |

If you already work inside an AI agent and only want the usual AI phrases gone, a skill is simpler.
This tool is for when the text should sound like one particular person.

**Paid humanizers** were not tested here. An [October 2026 study](https://arxiv.org/abs/2611.00359)
(a preprint) checked 11 of them. "Judged human" is the average over seven commercial detectors:

| | Documents with a changed or dropped number, name or quote | Judged human |
|---|---|---|
| WriteHuman | 65% | 96% |
| UndetectedGPT | 35% | 87% |
| CleverHumanizer | 50% | 81% |
| StealthGPT | 55% | 60% |
| Undetectable AI | 55% | 13% |
| All 11 | 35–65% | 13–96% |

Do not compare that table with the one above: the texts, the detectors and the fact check are
different. If beating commercial detectors is all you want, some paid tools have published results
for that and this one does not.

## Tips

- 5 to 10 real pieces in the same style as the target work best.
- Put habits and always/never words in "How I think and write" (`voices/<name>/about.md`).
- Read the warnings, and read the result too: the fact check is a simple text comparison.
- Deep uses about 3x as much, and usually sounds closer to you than Normal.
- The first rewrite with a new voice takes a little longer, because of step 1 above.
- If a school, employer or publisher asks you to disclose AI help, disclose it.

## Privacy

Your samples stay in `voices/` on your computer, and git ignores that folder. When you rewrite
something, the draft and some of your samples are sent to Anthropic's Claude. The server only
accepts requests from your own computer.

## Settings

| Variable | Default | |
|---|---|---|
| `HUMANIZER_MODEL` | `claude-opus-5-6` | Model that does the rewriting |
| `HUMANIZER_VOICES` | `voices/` | Where samples are kept |
| `ANTHROPIC_API_KEY` | not set | Use the API instead of the Claude Code login |

Through the API, `claude-opus-5-6` needs an account with 30-day data retention.

## Tests

```sh
python3 test_humanizer.py           # offline, no model calls
```

## License

[MIT](LICENSE)
