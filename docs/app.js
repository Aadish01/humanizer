// Browser port of the pipeline in humanizer.py. Prompts live in prompts.js.
const P = typeof PROMPTS !== "undefined" ? PROMPTS : require("./prompts.js");
const MODEL = "claude-opus-5-6", HELPER = "claude-sonnet-5-6";

async function llm(key, system, user, {schema, effort = "medium", model = MODEL} = {}) {
  const output_config = {effort};
  if (schema) output_config.format = {type: "json_schema", schema};
  let res, data;
  try {
    res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01",
        "anthropic-dangerous-direct-browser-access": "true"},
      body: JSON.stringify({model, max_tokens: 16000, system, messages: [{role: "user", content: user}], output_config}),
    });
    data = await res.json().catch(() => null);
  } catch (e) {
    throw new Error("Could not reach the Claude API. Check your connection (an ad blocker can also block it).");
  }
  if (!res.ok) {
    const detail = data && data.error && data.error.message || "no details";
    if (res.status === 401) throw new Error("The API key was rejected (401). Check that you pasted the whole key.");
    if (res.status === 429) throw new Error("Rate limited (429). Wait a little and try again. " + detail);
    throw new Error(`API error ${res.status}: ${detail}`);
  }
  if (!data) throw new Error("The API sent a reply that could not be read. Try again.");
  if (data.stop_reason !== "end_turn") {
    const why = {refusal: "the model refused this request", max_tokens: "the output was cut off (too long)"};
    throw new Error(`No usable output: ${why[data.stop_reason] || "unexpected stop"} (stop_reason=${data.stop_reason}).`);
  }
  const text = data.content.filter(b => b.type === "text").map(b => b.text).pop();
  if (!text || !text.trim()) throw new Error("The model returned no text.");
  if (!schema) return text.trim();
  try { return JSON.parse(text); } catch (e) { throw new Error("The model returned invalid JSON."); }
}

// ---------- samples ----------

const words = t => t.split(/\s+/).filter(Boolean).length;

function chunks(piece) {
  if (words(piece) <= 500) return [piece];
  const units = piece.split(/\n\s*\n/).flatMap(p => words(p) > 500 ? p.split(/(?<=[.!?।])\s+/) : [p]);
  const out = [];
  let cur = [], count = 0;
  for (const unit of units) {
    const n = words(unit);
    if (cur.length && count + n > 400) { out.push(cur.join("\n\n")); cur = []; count = 0; }
    cur.push(unit);
    count += n;
  }
  if (out.length && count < 100) out[out.length - 1] += "\n\n" + cur.join("\n\n");
  else if (cur.length) out.push(cur.join("\n\n"));
  return out;
}

const splitSamples = text => text.split(/^[ \t]*---[ \t\r]*$/m).map(p => p.trim()).filter(Boolean).flatMap(chunks);

// voice = {samples: textarea string, learned: [{text, draft}] oldest first, cache: {sample: AI version}}
function pickSamples({samples, learned}) {
  const newest = learned.map(l => l.text).reverse().slice(0, 4);
  const rest = [...splitSamples(samples), ...learned.map(l => l.text).slice(0, -4)];
  const k = Math.min(8 - newest.length, rest.length);
  const chosen = [];
  let total = 0;
  for (const text of newest.concat(Array.from({length: k}, (_, i) => rest[Math.floor(i * rest.length / k)]))) {
    const n = words(text);
    if (text && (!chosen.length || total + n <= 3000)) { chosen.push(text); total += n; }
  }
  return chosen;
}

function realPairs({learned}) {
  const pairs = [];
  let total = 0;
  for (const {draft, text} of [...learned].reverse()) {
    const n = words(draft || "") + words(text);
    if (draft && text && total + n <= 4000) {
      pairs.push([draft, text]);
      total += n;
      if (pairs.length === 3) break;
    }
  }
  return [pairs, total];
}

const plainSamples = voice => pickSamples(voice).filter(t => words(t) >= 30 && !voice.learned.some(l => l.draft && l.text === t));
const cached = (voice, t) => Object.hasOwn(voice.cache, t) ? voice.cache[t] : "";

async function makeExamples(key, voice) {
  const texts = plainSamples(voice);
  const need = 4 - realPairs(voice)[0].length - texts.filter(t => cached(voice, t)).length;
  const todo = texts.filter(t => !cached(voice, t)).slice(0, Math.max(need, 0));
  const errors = await Promise.all(todo.map(async t => {
    try { voice.cache[t] = await llm(key, P.AIFY, t, {effort: "low", model: HELPER}); }
    catch (e) { return e.message; }
  }));
  return [...new Set(errors.filter(Boolean))];
}

function pickPairs(voice) {
  let [pairs, total] = realPairs(voice);
  for (const text of plainSamples(voice)) {
    if (pairs.length >= 4) break;
    const draft = cached(voice, text), n = words(draft) + words(text);
    if (draft && total + n <= 4000) { pairs.push([draft, text]); total += n; }
  }
  return pairs;
}

// ---------- fact check ----------

const W = "[\\p{L}\\p{N}_]";
const FENCE = /```[^\n`]*\n([\s\S]*?)```/g;
const INLINE = /`([^`\n]+)`/g;
const URLS = /(?:https?:\/\/|www\.)[^\s<>"`“”]+/g;
const EMAIL = new RegExp("[\\p{L}\\p{N}_.+-]+@[\\p{L}\\p{N}_-]+(?:\\.[\\p{L}\\p{N}_-]+)+", "gu");
const QUOTES = [/"([^"\n]+)"/g, /“([^”\n]+)”/g,
  new RegExp(`(?<!${W})‘([^\\n]+?)’(?!${W})`, "gu"), new RegExp(`(?<!${W})'(\\S[^'\\n]*?)'(?!${W})`, "gu")];
const NUMBER_WORDS = new Map(["zero shunya शून्य", "one ek एक", "two do दो", "three teen तीन", "four char chaar चार",
  "five paanch panch पांच पाँच", "six chhe chhah chah छह छे छः", "seven saat सात", "eight aath आठ", "nine nau नौ",
  "ten das दस", "eleven gyarah ग्यारह", "twelve barah baarah बारह"]
  .flatMap((line, n) => line.split(" ").map(w => [w, String(n)])));
const NOT_NAMES = new Set("january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday".split(" "));

const all = (re, text) => Array.from(text.matchAll(re), m => m[1] ?? m[0]);
const count = (s, c) => s.split(c).length - 1;

const urls = text => all(URLS, text).map(u => {
  while (u && (".,;:!?'’*_।".includes(u.at(-1)) || (u.at(-1) === ")" && count(u, "(") < count(u, ")"))
    || (u.at(-1) === "]" && count(u, "[") < count(u, "]")))) u = u.slice(0, -1);
  return u;
});

const prose = text => [FENCE, INLINE, URLS, EMAIL].reduce((t, re) => t.replace(re, " "), text);
const plain = text => " " + text.toLowerCase().replace(/['’‘]/g, "").replace(/[\p{P}\p{S}]/gu, " ").split(/\s+/).filter(Boolean).join(" ") + " ";

function numbers(source) {
  const text = prose(source).replace(/[०-९]/g, d => String(d.charCodeAt(0) - 0x0966))
    .replace(/^[ \t]*\d{1,3}[.)](?=\s)/gm, " ")
    .replace(/(?<=\d),(?=\d)/g, "")
    .replace(/(?<=\d)\s*(?:%|percent\b|per cent\b|pratishat\b|प्रतिशत)/g, "%");
  const tokens = text.toLowerCase().match(/[a-z]+|[\u0900-\u0963]+/g) || [];
  return [new Set(text.match(/\d+(?:\.\d+)?%?/g)), new Set(tokens.map(t => NUMBER_WORDS.get(t)).filter(Boolean))];
}

function names(text) {
  const found = new Map();
  for (let line of prose(text).split("\n")) {
    line = line.replace(/^\s*(?:[-*•>]|\d+[.)])\s+/, "").trim();
    if (/^(#|\*\*|__)/.test(line)) continue;
    const long = (line.match(/[A-Za-z]+/g) || []).filter(w => w.length > 3);
    if (long.length > 1 && !/[.!?]$/.test(line) && long.every(w => /^[A-Z]/.test(w))) continue; // Title Case line
    for (const m of line.matchAll(new RegExp(`(?<!${W})[A-Z][A-Za-z]+`, "gu"))) {
      const before = line.slice(0, m.index).trimEnd(), low = m[0].toLowerCase();
      if (before && !".!?:\"“‘(—–|*।".includes(before.at(-1)) && !NOT_NAMES.has(low) && !found.has(low)) found.set(low, m[0]);
    }
  }
  return [...found.values()];
}

function checkFacts(source, output) {
  const problems = [];
  const code = all(FENCE, source).map(c => c.replace(/^\n+|\n+$/g, "")).concat(all(INLINE, source.replace(FENCE, " ")));
  for (const [label, items] of [["code", code], ["link", urls(source)], ["email", all(EMAIL, source)]])
    for (const item of new Set(items))
      if (item.trim() && !output.includes(item.replace(/\.+$/, ""))) problems.push(`Missing ${label}: ${item}`);
  const plainOut = plain(output), bare = source.replace(INLINE, " ").replace(FENCE, " ");
  for (const re of QUOTES)
    for (const quote of all(re, bare))
      if (words(quote) >= 3 && !plainOut.includes(plain(quote))) problems.push(`Missing or changed quote: "${quote}"`);
  const [src, srcWords] = numbers(source), [out, outWords] = numbers(output);
  problems.push(...[...src].filter(n => !out.has(n) && !outWords.has(n)).sort().map(n => "Missing number: " + n));
  problems.push(...[...out].filter(n => !src.has(n) && !srcWords.has(n)).sort().map(n => "Added number: " + n));
  const have = new Set((output.match(/[A-Za-z]+/g) || []).map(w => w.toLowerCase()));
  problems.push(...names(source).filter(n => !have.has(n.toLowerCase())).map(n => "Missing name: " + n));
  return problems;
}

// ---------- pipeline ----------

async function humanize(key, text, voice, {about = "", note = "", deep = false} = {}) {
  if (!text.trim()) throw new Error("There is no text to rewrite.");
  const failures = []; // a later step failing must not throw away a finished rewrite
  const errors = await makeExamples(key, voice);
  if (errors.length) failures.push("Could not prepare an example, went on without it: " + errors.join("; "));
  const samples = pickSamples(voice), pairs = pickPairs(voice);
  const shown = samples.length ? `<samples>\n${samples.map(s => `<sample>\n${s}\n</sample>`).join("\n")}\n</samples>\n` : "";
  let person = about.trim() ? `<about_the_person>\n${about.trim()}\n</about_the_person>\n` : "";
  if (note.trim()) person += `<note>\n${note.trim()}\n</note>\n`;
  const examples = pairs.length && samples.length ? "<examples_of_drafts_and_what_they_wrote>\n"
    + pairs.map(([d, t]) => `<example>\n<draft>\n${d}\n</draft>\n<theirs>\n${t}\n</theirs>\n</example>`).join("\n")
    + "\n</examples_of_drafts_and_what_they_wrote>\n" : "";
  const user = `${shown}${examples}${person}<draft>\n${text}\n</draft>`;
  const system = samples.length ? P.REWRITE : P.GENERIC;
  let piece = await llm(key, system, user);

  if (deep && samples.length) {
    try {
      const found = (await llm(key, P.AUDIT, `${shown}<questioned>\n${piece}\n</questioned>`, {schema: P.AUDIT_SCHEMA})).giveaways;
      if (found.length) {
        const findings = found.map(f => `- "${f.quote}": ${f.why}`).join("\n");
        piece = await llm(key, P.FIX, `${shown}${person}<source>\n${text}\n</source>\n<piece>\n${piece}\n</piece>\n<findings>\n${findings}\n</findings>`);
      }
    } catch (e) { failures.push("Deep pass failed, showing the earlier version: " + e.message); }
  }

  let problems = checkFacts(text, piece);
  if (problems.length) {
    try {
      const fixed = await llm(key, system, `${user}\n<piece>\n${piece}\n</piece>\n<problems>\nYour piece has these factual problems against the draft. Fix only these and return the full text.\n${problems.map(p => "- " + p).join("\n")}\n</problems>`);
      const left = checkFacts(text, fixed);
      if (left.length < problems.length) { piece = fixed; problems = left; }
    } catch (e) { failures.push("Repair call failed: " + e.message); }
  }
  return {text: piece, warnings: problems.concat(failures), samplesUsed: samples.length};
}

if (typeof module !== "undefined") module.exports = {llm, pickSamples, pickPairs, makeExamples, checkFacts, humanize, MODEL, HELPER};

// ---------- page ----------

if (typeof document !== "undefined") {
  const $ = id => document.getElementById(id);
  const SAVED = ["samples", "about", "note"];
  const load = (name, fallback) => { try { return JSON.parse(localStorage.getItem("humanizer." + name)) ?? fallback; } catch (e) { return fallback; } };
  const store = (name, value) => { try { localStorage.setItem("humanizer." + name, JSON.stringify(value)); } catch (e) { $("error").textContent = "This browser would not save your data (storage full or blocked)."; } };
  let sent = null; // draft behind the current result
  let running = false;

  $("demoDraft").textContent = DEMO.draft;
  const show = (i, focus) => {
    $("demoText").textContent = DEMO.people[i].text;
    [...$("people").children].forEach((b, j) => {
      b.setAttribute("aria-selected", i === j); b.tabIndex = i === j ? 0 : -1;
      if (i === j && focus) b.focus();
    });
  };
  DEMO.people.forEach((p, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("role", "tab"); b.textContent = p.label; b.onclick = () => show(i);
    b.onkeydown = e => {
      const n = DEMO.people.length, step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: n - 1, ArrowUp: n - 1}[e.key];
      if (step) { e.preventDefault(); show((i + step) % n, true); }
    };
    $("people").append(b);
  });
  show(0);

  const showSaved = () => {
    const n = splitSamples($("samples").value).length;
    $("saved").textContent = n ? `Saved: ${n} ${n === 1 ? "piece" : "pieces"}` : "";
  };
  $("key").value = sessionStorage.getItem("humanizer.key") || "";
  $("key").oninput = () => sessionStorage.setItem("humanizer.key", $("key").value.trim());
  for (const id of SAVED) { $(id).value = load(id, ""); $(id).oninput = () => store(id, $(id).value); }
  $("samples").oninput = () => { $("err1").textContent = ""; store("samples", $("samples").value); showSaved(); };
  $("source").oninput = () => $("err2").textContent = "";
  showSaved();
  $("result").oninput = () => { if (!$("result").value.trim()) sent = null; };

  const askKey = message => {
    $("keyerr").textContent = message;
    $("keypanel").hidden = false;
    $("key").focus();
  };

  const run = async () => {
    if (running) return;
    for (const id of ["error", "err1", "err2", "keyerr", "status", "forgot"]) $(id).textContent = "";
    const need = (box, err, message) => { $(err).textContent = message; $(box).focus(); };
    if (!$("samples").value.trim() && !load("learned", []).length) return need("samples", "err1", "Paste something you wrote here first.");
    if (!$("source").value.trim()) return need("source", "err2", "Paste the AI text here first.");
    const key = $("key").value.trim();
    if (!key) return askKey("");
    $("keypanel").hidden = true;
    const start = Date.now(), go = $("go");
    const tick = () => go.textContent = `Working… ${Math.round((Date.now() - start) / 1000)}s`;
    running = go.disabled = $("forget").disabled = true; tick();
    const timer = setInterval(tick, 1000);
    $("warnings").replaceChildren();
    try {
      const draft = $("source").value;
      const voice = {samples: $("samples").value, learned: load("learned", []), cache: load("cache", {})};
      let r;
      try { r = await humanize(key, draft, voice, {about: $("about").value, note: $("note").value, deep: $("deep").checked}); }
      finally { store("cache", voice.cache); } // keep examples already paid for
      $("result").value = r.text;
      sent = draft;
      for (const w of r.warnings) { const li = document.createElement("li"); li.textContent = w; $("warnings").append(li); }
      $("out").hidden = false;
      $("status").textContent = `Done in ${Math.round((Date.now() - start) / 1000)}s, ${r.samplesUsed} samples used.`;
      $("out").scrollIntoView({block: "nearest"});
    } catch (e) {
      if (e.message.includes("(401)")) askKey(e.message); // let them fix a wrong key
      else $("error").textContent = e.message;
    }
    clearInterval(timer); running = go.disabled = $("forget").disabled = false; go.textContent = "Make it sound like me";
  };
  $("go").onclick = run;
  $("continue").onclick = () => $("key").value.trim() ? run() : askKey("Paste your key here first.");
  $("key").onkeydown = e => { if (e.key === "Enter") $("continue").click(); };
  $("copy").onclick = async () => {
    try { await navigator.clipboard.writeText($("result").value); $("status").textContent = "Copied."; }
    catch (e) { $("status").textContent = "Could not copy. Select the text and copy it yourself."; }
  };
  $("learn").onclick = () => {
    const text = $("result").value.trim();
    if (!text) { $("status").textContent = "There is no text to save."; return; }
    $("error").textContent = "";
    store("learned", [...load("learned", []), {text, draft: (sent || "").trim()}].slice(-30));
    $("status").textContent = $("error").textContent || "Saved. It will learn from this.";
  };
  $("forget").onclick = () => {
    if (!confirm("Delete your key, samples, notes, examples and saved edits from this browser?")) return;
    [...SAVED, "learned", "cache"].forEach(n => localStorage.removeItem("humanizer." + n));
    sessionStorage.removeItem("humanizer.key");
    for (const id of [...SAVED, "key", "source", "result"]) $(id).value = "";
    for (const id of ["error", "err1", "err2", "keyerr", "status", "saved"]) $(id).textContent = "";
    $("warnings").replaceChildren();
    $("out").hidden = $("keypanel").hidden = true;
    sent = null;
    $("forgot").textContent = "Your data was deleted.";
  };
}
