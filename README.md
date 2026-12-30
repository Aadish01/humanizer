# Humanizer

Rewrites AI text in your own voice, learned from things you have actually written.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue?style=flat)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue?style=flat)

![One AI draft about a moved team lunch, rewritten for three people: one texts in a hurry in lowercase, one writes short and plain, one is warm and chatty. ](assets/example.svg)

## Why not just use another humanizer?

Most humanizers remove AI phrases. This one also learns how **you** write, and remembers it.

| | This tool | [blader/humanizer](https://github.com/blader/humanizer) | ChatGPT or Claude: "make it human" |
|---|:---:|:---:|:---:|
| Removes AI phrases | ✅ | ✅ | ✅ |
| Can copy your writing style | ✅ | ✅ | If you paste samples |
| Saves your samples for next time | ✅ | ❌ | Depends on the app |
| Learns when you correct it | ✅ | ❌ | Depends on the app |
| Code checks that facts survived | ✅ | ❌ | ❌ |
| Has its own web page | ✅ | ❌ | ✅ |
| Works well with no samples | Basic | ✅ | Basic |

**Use this one** if the text should sound like you. **Use blader/humanizer** if you have no writing samples and just want AI phrases gone.

### Does it really work better?

We gave both tools the same 16 AI-written blog posts and the same samples from 16 real bloggers. Longer bar is better:

![Which rewrite sounds more like the real person: this tool 32 of 32, blader/humanizer 0 of 32. Passed as human on the TMR detector: this tool 13 of 16, blader/humanizer 0 of 16. Passed as human on the Desklib detector: both 14 of 16.](assets/compare.svg)

Neither tool changed or invented facts. On short messages the two can come out very similar; the gap showed on blog-length text. [Full results](eval/RESULTS.md) · [Run the test yourself](eval/)

## Install

```bash
git clone https://github.com/Aadish01/humanizer.git
cd humanizer
python3 humanizer.py serve
```

Or add it to Claude Code, Codex, Cursor and other agents as a skill:

```bash
npx skills add Aadish01/humanizer
```

You need Python 3.9+ and a [Claude Code](https://code.claude.com/docs/en/overview) login. No login? Set `ANTHROPIC_API_KEY` and run `pip install anthropic` (Python 3.10+).

## Use

1. Open http://127.0.0.1:8765.
2. Under **Your voice**, paste 5 to 10 things you wrote yourself.
3. Paste an AI draft and press **Humanize**.
4. Fix anything that sounds off and press **Save my edited version**. It learns from your edits.

Turn on **Deep** for the best quality (about 3x the usage).

From the terminal:

```bash
python3 humanizer.py voice add me post1.txt post2.txt
python3 humanizer.py run draft.txt --voice me --deep
python3 humanizer.py learn edited.txt --draft draft.txt --voice me  # after you fix the result
```

## Good to know

- **It is not undetectable.** Pangram and GPTZero were not tested, and newer Claude models [watermark their text](https://www.anthropic.com/news/claude-text-watermark).
- **Your own writing still wins.** Judges nearly always preferred the person's real text to the rewrite.
- **The test is small:** 16 English bloggers and AI judges, no human ones.
- **Check the facts.** The tool compares numbers, names, links and quotes with the draft and warns you, but read the result too.
- **Privacy:** samples are stored on your computer. Drafts and some samples are sent to Anthropic's Claude for the rewrite.
- **A Claude Code login is for your own use.** To serve other people, use an API key.
- If a school, employer or publisher asks you to disclose AI help, disclose it.

## License

[MIT](LICENSE)
