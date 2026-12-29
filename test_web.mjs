// node test_web.mjs  (no network: fetch is faked)
import assert from "node:assert/strict";
import {createRequire} from "node:module";
const app = createRequire(import.meta.url)("./docs/app.js");

const calls = [];
let reply;
globalThis.fetch = async (url, init) => {
  const body = JSON.parse(init.body);
  calls.push({url, headers: init.headers, body});
  const [status, text] = reply(body);
  return {ok: status === 200, status, json: async () => status === 200
    ? {stop_reason: "end_turn", content: [{type: "thinking"}, {type: "text", text}]} : {error: {message: text}}};
};
const long = tag => `${tag} ` + "word ".repeat(35).trim();
const voice = () => ({samples: [1, 2, 3, 4, 5].map(i => long("s" + i)).join("\n---\n"),
  learned: [{text: "edited by me", draft: "the ai draft"}], cache: {}});

// request shape, pair building, caching
reply = b => [200, b.model === app.HELPER ? "ai version" : "rewritten"];
const v = voice();
let r = await app.humanize("sk-test", "a draft", v, {note: "short", about: "me"});
assert.deepEqual(r, {text: "rewritten", warnings: [], samplesUsed: 6});
assert.equal(calls.length, 4);  // 3 examples (1 real pair + 3) and the rewrite
const main = calls.at(-1);
assert.equal(main.url, "https://api.anthropic.com/v1/messages");
assert.deepEqual(main.headers, {"content-type": "application/json", "x-api-key": "sk-test",
  "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true"});
assert.deepEqual(Object.keys(main.body), ["model", "max_tokens", "system", "messages", "output_config"]);
assert.equal(main.body.model, "claude-opus-5-6");
assert.equal(main.body.max_tokens, 16000);
assert.deepEqual(calls[0].body.output_config, {effort: "low"});
const user = main.body.messages[0].content;
assert.match(user, /^<samples>\n<sample>\nedited by me\n<\/sample>/);
assert.equal(user.split("<example>").length - 1, 4);
assert.match(user, /<draft>\nthe ai draft\n<\/draft>\n<theirs>\nedited by me/);
assert.ok(user.endsWith("<about_the_person>\nme\n</about_the_person>\n<note>\nshort\n</note>\n<draft>\na draft\n</draft>"));
calls.length = 0;
await app.humanize("k", "a draft", v);
assert.equal(calls.length, 1);  // cached

// deep: rewrite, audit with schema, fix
calls.length = 0;
reply = b => [200, b.output_config.format ? JSON.stringify({giveaways: [{quote: "q", why: "w"}]}) : "out"];
await app.humanize("k", "a draft", v, {deep: true});
assert.equal(calls.length, 3);
assert.equal(calls[1].body.output_config.format.type, "json_schema");
assert.match(calls[2].body.messages[0].content, /<findings>\n- "q": w\n<\/findings>/);

// fact repair
calls.length = 0;
reply = () => [200, calls.length === 1 ? "no number" : "we have 5"];
r = await app.humanize("k", "We have 5.", v);
assert.equal(r.text, "we have 5");
assert.deepEqual(r.warnings, []);
assert.match(calls[1].body.messages[0].content, /- Missing number: 5/);

// errors
reply = () => [401, "bad"];
await assert.rejects(app.humanize("k", "x", v), /API key was rejected/);
reply = () => [429, "slow down"];
await assert.rejects(app.humanize("k", "x", v), /Rate limited/);

// fact check, same cases as test_humanizer.py
const f = app.checkFacts;
for (const [a, b, want = []] of [
  ["It grew 30% in 2024.", "In 2024 it grew 30%."],
  ["It grew 30%.", "It grew 30.", ["Missing number: 30%", "Added number: 30"]],
  ["It grew 30 percent.", "It grew 30%."],
  ["We have 5 users.", "We have users.", ["Missing number: 5"]],
  ["We have users.", "We have 50 users.", ["Added number: 50"]],
  ["Paid 1,00,000 and 2,500.", "Paid 100000 and 2500."],
  ["कुल ४५ लोग", "कुल 45 लोग"],
  ["1. apples\n2) pears", "apples and pears"],
  ["I have 3 dogs.", "I have three dogs."],
  ["mere paas 2 kitab", "mere paas do kitab"],
  ["मेरे पास 7 किताबें", "मेरे पास सात किताबें"],
  ["We do this one thing.", "We do this."],
  ["three dogs", "3 dogs"],
  ["See https://x.io/a1?v=2.", "see https://x.io/a1?v=2 ok"],
  ["See https://x.io/a1.", "see it", ["Missing link: https://x.io/a1"]],
  ["Mail a@b.com and run `ls -l`.", "mail and run", ["Missing code: ls -l", "Missing email: a@b.com"]],
  ["```sh\nrm x\n```", "```sh\nrm x\n```"],
  ["He said “ship it on Friday, ok”.", 'he said "Ship it on friday ok"'],
  ['He said "ship it today".', "he said to ship", ['Missing or changed quote: "ship it today"']],
  ["We met Priya in Pune on Monday.", "met priya in pune"],
  ["We met Priya there.", "We met them there.", ["Missing name: Priya"]],
  ["## The Big Plan\nThe Road Ahead\n**Key Point:** ok. Then go.", "ok then go"],
]) assert.deepEqual(f(a, b), want, a);
// cache busting: each script URL carries ?v=<first 8 hex of its sha256>; run `node test_web.mjs --stamp` after editing a script
{
  const {readFileSync, writeFileSync} = await import("node:fs");
  const {createHash} = await import("node:crypto");
  const page = new URL("./docs/index.html", import.meta.url);
  let html = readFileSync(page, "utf8");
  const hash = f => createHash("sha256").update(readFileSync(new URL("./docs/" + f, import.meta.url))).digest("hex").slice(0, 8);
  if (process.argv.includes("--stamp")) {
    html = html.replace(/<script src="([\w.-]+\.js)(\?v=\w*)?"><\/script>/g, (_, f) => `<script src="${f}?v=${hash(f)}"></script>`);
    writeFileSync(page, html);
  }
  const scripts = [...html.matchAll(/<script src="([^"?]+)(?:\?v=(\w+))?"><\/script>/g)];
  assert.deepEqual(scripts.map(m => m[1]), ["prompts.js", "demo.js", "app.js"]);
  for (const [, f, v] of scripts) assert.equal(v, hash(f), `${f}: ?v= is stale, run node test_web.mjs --stamp`);
}
console.log("ok");
