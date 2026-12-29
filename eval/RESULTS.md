# Full results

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
