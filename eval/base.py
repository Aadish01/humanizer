import json, sys
from concurrent.futures import ThreadPoolExecutor
from llm import llm, cost
sys.dont_write_bytecode = True
A = json.load(open('authors.json')); ids = list(A)[28:44]; BL = open('rival/blader.md').read()
SUM = 'Summarize a text as neutral content notes in third person, with every concrete detail (names, numbers, places, events, opinions held). No quotes of the wording, no comment on style. Return only the notes.'
ai_of = lambda t: llm('You are a helpful AI assistant. Write polished, engaging content for users.', f'Write a first-person blog post of about {len(t.split())} words based on these notes. Include all the details.\n\n{llm(SUM, t)}', model='claude-sonnet-4-6', effort='low')
def run(i):
    h = A[i][13]; ai = ai_of(h); S = '<samples>\n' + '\n'.join(f'<sample>\n{t}\n</sample>' for t in A[i][:8]) + '\n</samples>\n'
    return i, dict(human=h, ai=ai, rival=llm(BL + '\n\nReturn only the final rewritten text.', f'My writing samples:\n{S}\nHumanize this draft in my voice:\n<draft>\n{ai}\n</draft>'))
with ThreadPoolExecutor(12) as ex: R = dict(ex.map(run, ids))
json.dump(R, open('final.json', 'w')); print('base done', len(R), round(cost[0], 2))
