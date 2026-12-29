# Humanizer

Rewrites AI text in your own voice, learned from things you have actually written.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue?style=flat)](LICENSE) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue?style=flat)

![One AI draft about a moved team lunch, rewritten for three people: one texts in a hurry in lowercase, one writes short and plain, one is warm and chatty. ](assets/example.svg)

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
```

## How it compares

Tested against [blader/humanizer](https://github.com/blader/humanizer), the best-known open-source humanizer, with the same 16 AI drafts and the same writing samples from 16 real bloggers:

| | blader/humanizer | This tool |
|---|---|---|
| Picked as sounding more like the person | 0 of 32 | **32 of 32** |
| Called AI by the TMR detector | 16 of 16 | **3 of 16** |
| Called AI by the Desklib detector | 2 of 16 | 2 of 16 |
| Changed or invented facts | 0 | 0 |
| Works well without writing samples | **Yes** | Basic clean-up only |

This tool ran in Normal mode. Two AI judges did the picking, and both gave the same score. [Full results](eval/RESULTS.md) · [Run the test yourself](eval/)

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
