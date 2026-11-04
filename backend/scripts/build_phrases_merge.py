# -*- coding: utf-8 -*-
"""词组库扩充: 现有345 + 补充3部分 → zsb_phrases.json（带分类 cat）。"""
import json, importlib.util, re

DATA = 'backend/app/data/zsb_phrases.json'

def load_part(name):
    spec = importlib.util.spec_from_file_location(name, f'backend/scripts/{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.P

new_phrases = []
for p in ['phrases_part1','phrases_part2','phrases_part3']:
    new_phrases.extend(load_part(p))
print('new phrases:', len(new_phrases))

existing = json.load(open(DATA,'r',encoding='utf-8'))
print('existing phrases:', len(existing))

QUANT_STARTS = ('a number of','the number of','a great deal of','plenty of','a variety of',
 'a series of','a lot of','lots of','a few','a little','a bit','a great many','a large number of',
 'a large amount of','a large quantity of','large quantities of','a pair of','a piece of','a kind of',
 'a sort of','a set of','a group of','a crowd of','a team of','a sum of','a part of','a cup of',
 'a glass of','a bottle of','a bowl of','a bag of','a basket of','hundreds of','thousands of',
 'millions of','dozens of','scores of','two thirds of','three quarters of','the majority of',
 'the rest of','the whole of','a lack of','a waste of','an average of','a total of','a percentage of',
 'a ratio of','a speed of','a distance of','a height of','a length of','a width of','a depth of',
 'at the age of','at a speed of','no more than','not more than','more than','less than','at least',
 'at most','far from','anything but','nothing but','all but','every other day','every now and then')
PREP_STARTS = ('in ','on ','at ','by ','out of ','for ','with ','without ','under ','beyond ','from ',
 'to ','up ','as ','according to ','apart from ','because of ','due to ','except ','instead of ',
 'owing to ','regardless of ','thanks to ','compared with ','compared to ','to one','to the ','to some',
 'to a ','with the ','within ','towards ','toward ','despite ')
CORR_MARK = ('not only','either','neither','both','as if','as though','so that','such as','even if',
 'even though','no sooner','hardly','would rather','rather than','prefer','as long as','as soon as',
 'no matter','whatever','whoever','whenever','wherever','the more','what is','what\'s','in a word',
 'in conclusion','to sum up','to conclude','in brief','in summary','that is','in other words','or rather',
 'as a whole','on the whole','for example','for instance','in this case','in that case','under no',
 'on no account','in no case','by no means','generally speaking','frankly speaking','strictly speaking',
 'last but not least','more importantly','most importantly','first of all','to make matters worse',
 'as a matter of fact','as a rule','as usual','as follows','as regards','as opposed to','as distinct from')

VERB_PREP_RE = re.compile(r'^[a-z]+\s+(for|to|of|with|from|on|at|in|about|off|up|down|out|over|after|into|as|against|through|upon|away|across|ahead|back|aside|forward|along|around|behind|by|for|off)\b')

OVERRIDE = {
 'above all':'介词短语','after all':'介词短语','according to':'介词短语','apart from':'介词短语',
 'because of':'介词短语','due to':'介词短语','instead of':'介词短语','owing to':'介词短语',
 'regardless of':'介词短语','thanks to':'介词短语','hand in hand':'介词短语','side by side':'介词短语',
 'step by step':'介词短语','one another':'介词短语','more or less':'介词短语','sooner or later':'介词短语',
 'now that':'关联短语','the same as':'关联短语','no sooner...than':'关联短语','hardly...when':'关联短语',
 'bring back':'动词短语','come across':'动词短语','come true':'动词短语','get along':'动词短语',
 'go ahead':'动词短语','go by':'动词短语','have access to':'动词短语','have something to do with':'动词短语',
 'hold back':'动词短语','look back':'动词短语','look forward to':'动词短语','make use of':'动词短语',
 'put aside':'动词短语','put forward':'动词短语','set aside':'动词短语','take advantage of':'动词短语',
 'take back':'动词短语','take care of':'动词短语','take charge of':'动词短语','take notice of':'动词短语',
 'take part in':'动词短语','take place':'动词短语','think highly of':'动词短语',
 'look forward to':'动词短语','make use of':'动词短语',
}

def categorize(phrase):
    p = phrase.strip().lower()
    if p in OVERRIDE:
        return OVERRIDE[p]
    if p.startswith('be '):
        return 'be+形+介词'
    if p.startswith(QUANT_STARTS):
        return '数量短语'
    if any(m in p for m in CORR_MARK):
        return '关联短语'
    if p.startswith(PREP_STARTS):
        return '介词短语'
    if VERB_PREP_RE.match(p):
        return '动词短语'
    return '其他'

merged = {}
for it in existing:
    phrase = it.get('phrase','').strip()
    if not phrase:
        continue
    merged[phrase.lower()] = dict(it)
    merged[phrase.lower()]['cat'] = categorize(phrase)

for (phrase, meaning, cat) in new_phrases:
    k = phrase.strip().lower()
    if k in merged:
        merged[k]['cat'] = cat
        continue
    merged[k] = {'phrase': phrase, 'meaning': meaning, 'cat': cat}

result = sorted(merged.values(), key=lambda x: x['phrase'].lower())
json.dump(result, open(DATA,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('total phrases:', len(result))
from collections import Counter
print(Counter(x.get('cat','?') for x in result))
for x in result:
    if x.get('cat') == '其他':
        print('OTHER:', x['phrase'])
