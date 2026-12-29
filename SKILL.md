---
name: humanizer
description: Rewrites AI-written text in the user's own voice from their saved writing samples. Use when the user asks to humanize text or make it sound like them.
license: MIT
---

# Humanizer

Run the bundled script. Do not rewrite the text yourself.

## Setup

`SKILL_DIR` is the folder holding this file. Always set this, so samples survive skill updates:

```bash
export HUMANIZER_VOICES="$HOME/.humanizer/voices"
```

If your shell does not keep variables between commands, put it in front of each command.

If `humanizer.py` is missing beside this file, tell the user to `git clone https://github.com/Aadish01/humanizer.git` and use that folder as `SKILL_DIR`.

Needs Python 3.9+ and either the `claude` command logged in, or `ANTHROPIC_API_KEY` plus `pip install anthropic`.

## Steps

1. Check for a voice: `python3 "$SKILL_DIR/humanizer.py" voice list`
2. If there is none, ask the user for 5-10 pieces they wrote themselves (30+ words each). Save each to a temp file, then:
   `python3 "$SKILL_DIR/humanizer.py" voice add me FILE...`
   Never invent samples, and never use AI text as a sample.
3. Write the draft to a temp file, then:
   `python3 "$SKILL_DIR/humanizer.py" run FILE --voice me [--note "..."] [--deep]`
   Use `--deep` when the user wants the best quality (about 3x the usage). Allow several minutes.
4. stdout is the rewrite: return it unchanged. stderr lines starting `warning:` are facts to check: show them to the user.

## Tell the user

- The draft and samples are sent to Anthropic's Claude.
- Don't promise the result is undetectable.
