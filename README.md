# Humanizer

Rewrites AI text in your own voice, learned from things you have actually written.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue?style=flat)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue?style=flat)

![One AI draft about a moved team lunch, rewritten for three people: one texts in a hurry in lowercase, one writes short and plain, one is warm and chatty. The full text is in the table below.](assets/example.svg)

```bash
git clone https://github.com/Aadish01/humanizer.git
cd humanizer
python3 humanizer.py serve
```

Open http://127.0.0.1:8765, paste a few things you wrote under **Your voice**, paste an AI draft, and press **Humanize**.

You need Python 3.9+ and either a [Claude Code](https://code.claude.com/docs/en/overview) login or a Claude [API key](#model-access). Nothing else to install with the login.

Or add it to Claude Code, Codex, Cursor and other agents as a skill:

```bash
npx skills add Aadish01/humanizer
```

[Compared with blader/humanizer](#compared-with-bladerhumanizer) · [How it works](#how-it-works) · [Usage](#usage) · [Other alternatives](#other-alternatives) · [Limits](#limits)

## Match your voice

Take a typical AI draft:

> We are thrilled to announce that our team lunch has been rescheduled! Due to unforeseen maintenance at the venue, the event will now take place on Thursday, March 12 instead of Tuesday, March 10. Our new location, Lakeside Cafe, offers a vibrant atmosphere that fosters meaningful connection. Please ensure that you share your dietary preferences with Priya by Friday. We can't wait to see you there!

The result depends on whose samples you give it:

| One of their samples | Their version of the draft |
|---|---|
| movie is at 8 not 8:30, i read it wrong my bad. im getting there a bit early to grab seats so just text me when ur outside and ill come find u. also its freezing in there bring a jacket | hey so team lunch got moved, its thursday march 12 now not tuesday march 10, the venue has some maintenance thing going on. were doing it at lakeside cafe instead. pls tell priya ur dietary stuff by friday |
| Deploy moved to 16:00. The migration took longer than planned because the orders table has 40M rows and no index on created_at. Added the index, reran it, 12 minutes. Nobody needs to do anything. If you see timeouts before 16:00, that's why. | Team lunch moved to Thursday, March 12, was Tuesday, March 10. The venue has unplanned maintenance. We're going to Lakeside Cafe instead. Tell Priya your dietary preferences by Friday. |
| Well, we got there in the end! The boiler man came at last on Wednesday, terribly nice, and the house is warm again. So book club is back here after all, same time, seven o'clock. Do bring slippers, the hall floor is still like ice! | Just to let you know, the team lunch has had to move, as there's some maintenance going on at the venue. It will now be on Thursday, March 12 instead of Tuesday, March 10, and we'll be at Lakeside Cafe. Do tell Priya by Friday what you can and can't eat! |

The three people are made up, with five short samples each. The rewrites are the tool's real output, unedited.

## Compared with blader/humanizer

[blader/humanizer](https://github.com/blader/humanizer) is the best-known open-source humanizer, so it is the one to measure against. Both tools got the same 16 AI drafts and the same 8 writing samples from each of 16 real bloggers.

**Which rewrite sounds more like the person?** Two AI judges picked this tool every time, in both modes:

| Judge | Normal wins | Deep wins |
|---|---|---|
| Claude Sonnet 5.6 | **32 of 32** | **32 of 32** |
| Claude Opus 5.6 | **32 of 32** | **32 of 32** |

Each of the 16 texts was judged twice, with the order swapped.

**How many of the 16 texts were called AI?** Lower is better:

| | Real person | AI draft | blader/humanizer | This tool, Normal | This tool, Deep |
|---|---|---|---|---|---|
| [TMR detector](https://huggingface.co/Oxidane/tmr-ai-text-detector) | 1 | 16 | 16 | **3** | 4 |
| [Desklib detector](https://huggingface.co/desklib/ai-text-detector-v1.01) | 0 | 8 | 2 | 2 | **0** |
| Claude Sonnet 5.6 | 0 | 16 | 13 | **0** | **0** |
| Claude Opus 5.6 | 0 | 16 | 16 | **7** | **7** |

**Facts:** a tie. An AI fact checker found nothing changed or invented by either tool. Normal left out one fact; Deep and blader/humanizer left out none.

The test scripts are in [eval/](eval/).

**What each one is for:**

| | This tool | blader/humanizer |
|---|---|---|
| Best at | Sounding like one particular person | Removing AI phrasing from any English text |
| Without writing samples | Basic clean-up | Full set of 26 documented patterns |
| Your samples | Saved once, reused every time | Pasted with the request |
| Learns from your edits | Yes | Not documented |
| Fact check | Code compares the texts, then one repair | The model checks its own work |
| Where it runs | Web page, command line, HTTP API, or as an agent skill | Inside Claude Code, Codex, Cursor and other agents |
| Edits files in place | No | Yes |

If you have no samples to give, use theirs. If the text has to sound like you, use this one. See [Limits](#limits) for what the test does not show.

## How it works

1. **Learns from your samples.** It makes an AI version of up to 4 of your samples (30+ words each), so the model sees how an AI says something next to how you said it. This happens once per voice.
2. **Rewrites the draft.** It keeps the content and drops the AI's framing, wording and order.
3. **Deep, if you turn it on.** A second pass finds what still gives the text away and reworks it.
4. **Checks the facts.** Code compares numbers, names, links, quotes and code with the draft, asks for one repair, and warns you about anything left.
5. **Learns from your edits.** Fix the result, press **Save my edited version**, and your real edit is used ahead of the automatic examples.

## Usage

| What you want | How |
|---|---|
| Web page | `python3 humanizer.py serve` |
| Add your writing | `python3 humanizer.py voice add me post1.txt post2.txt` |
| Rewrite a file | `python3 humanizer.py run draft.txt --voice me` |
| Best quality | add `--deep` (about 3x the usage) |
| Give an instruction | add `--note "shorter, for a client"` |
| List voices | `python3 humanizer.py voice list` |

Over HTTP, while the server is running:

```bash
curl -s http://127.0.0.1:8765/humanize -H 'Content-Type: application/json' \
  -d '{"text":"Your AI draft here.","voice":"me","note":"","deep":false}'
```

### Model access

The tool needs a Claude model, through one of:

- **Claude Code login** (default). It uses the `claude` command. For your own use only.
- **API key.** Set `ANTHROPIC_API_KEY` and run `pip install anthropic` (needs Python 3.10+). Required if you serve other people.

### Get better results

- Give it 5 to 10 real pieces in the same style as what you want rewritten.
- Put words you always or never use in **How I think and write**.
- Edit the result and save it, so later rewrites learn from what you changed.
- Read the result before you send it. The fact check is a simple text comparison.

## Other alternatives

**[harshaneel/humanize](https://github.com/harshaneel/humanize)** is a skill for AI agents that also accepts a writing sample and comes with an AI-text checker. It was not tested here. Its README says GPTZero and Pangram still score its output as 99–100% AI.

**Paid humanizers** were not tested here either. An [October 2026 preprint](https://arxiv.org/abs/2611.00359) checked 11 of them:

| | Documents with a changed or dropped number, name or quote | Judged human by 7 commercial detectors, average |
|---|---|---|
| WriteHuman | 65% | 96% |
| UndetectedGPT | 35% | 87% |
| CleverHumanizer | 50% | 81% |
| StealthGPT | 55% | 60% |
| Undetectable AI | 55% | 13% |
| All 11 | 35–65% | 13–96% |

Those numbers can't be compared with the test above: the texts, detectors and fact check are different. If all you want is to beat commercial detectors, some paid tools have published results for that and this one does not.

## Limits

- **It is not undetectable.** Pangram and GPTZero were not tested; expect them to catch more than the open detectors above.
- **The real you still wins.** Next to the person's own text on the same topic, the rewrite won 0 or 1 of 32 comparisons, depending on the judge and mode.
- **The test is small.** 16 English bloggers, old posts, AI judges, no human judges. This tool's prompts were tuned with Sonnet as the judge, on other writers.
- **blader/humanizer 5.0.2 was run as a plain prompt** on Claude Opus 5.6, the same model this tool used, not inside an agent. Its authors say it isn't built to bypass detectors.
- **Watermarks stay.** Newer Claude models put a [statistical watermark](https://www.anthropic.com/news/claude-text-watermark) in their text, and this tool does not remove it.
- **English works best.** Hindi works, but noticeably worse.
- If a school, employer or publisher asks you to disclose AI help, disclose it.

## Privacy

Your samples stay in `voices/` on your computer, and git ignores that folder. When you rewrite something, the draft and some of your samples are sent to Anthropic's Claude. The server only accepts requests from your own computer.

## Settings

| Variable | Default | |
|---|---|---|
| `HUMANIZER_MODEL` | `claude-opus-5-6` | Model that does the rewriting |
| `HUMANIZER_VOICES` | `voices/` | Where samples are kept |
| `ANTHROPIC_API_KEY` | not set | Use the API instead of the Claude Code login |

Through the API, `claude-opus-5-6` needs an account with 30-day data retention.

Run the tests with `python3 test_humanizer.py`. They work offline and make no model calls.

## License

[MIT](LICENSE)
