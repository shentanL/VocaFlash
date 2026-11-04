# -*- coding: utf-8 -*-
"""合并 现有86族 + 爬取词族 + 手工补充(含不规则动词) → word_forms.json（500+族）。
规则: base 去重；同 base 取 forms 并集；zh 以补充库优先；~过去式/~过去分词 占位替换为 base 中文；base 缺失时自动补 base 形式。"""
import json, importlib.util

DATA = 'backend/app/data/word_forms.json'

def load_part(name):
    spec = importlib.util.spec_from_file_location(name, f'backend/scripts/{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.F

parts = ['forms_part_a','forms_part_b','forms_part_c','forms_part_d',
         'forms_part_e1a','forms_part_e1b','forms_part_f','forms_part_g','forms_part_h']
curated = []
for p in parts:
    curated.extend(load_part(p))
print('curated families:', len(curated))

existing = json.load(open(DATA,'r',encoding='utf-8')).get('forms', [])
print('existing families:', len(existing))

scraped = json.load(open('_tmp_forms_families.json','r',encoding='utf-8'))
scraped = [f for f in scraped if len(f['words']) >= 2]
print('scraped families:', len(scraped))

def fam_key(base):
    return base.strip().lower()

merged = {}
for fam in existing:
    merged[fam_key(fam['base'])] = {'base': fam['base'], 'zh': fam.get('zh',''),
                                    'forms': list(fam.get('forms', []))}

for f in scraped:
    k = fam_key(f['base'])
    if k not in merged:
        merged[k] = {'base': f['base'], 'zh': f['base_zh'], 'forms': []}
    cur = {x['form'].lower() for x in merged[k]['forms']}
    for w in f['words']:
        if w['word'].lower() not in cur:
            merged[k]['forms'].append({'pos': w['pos'], 'form': w['word'], 'zh': w['zh']})
            cur.add(w['word'].lower())

def expand_zh(zh, fam_zh):
    if zh.startswith('~'):
        return f'{fam_zh}({zh[1:]})'
    return zh

for (base, zh, forms) in curated:
    k = fam_key(base)
    if k not in merged:
        merged[k] = {'base': base, 'zh': zh, 'forms': []}
    else:
        merged[k]['zh'] = zh
    cur = {x['form'].lower() for x in merged[k]['forms']}
    for pos, form, z in forms:
        ez = expand_zh(z, merged[k]['zh'])
        if form.lower() not in cur:
            merged[k]['forms'].append({'pos': pos, 'form': form, 'zh': ez})
            cur.add(form.lower())
        else:
            for x in merged[k]['forms']:
                if x['form'].lower() == form.lower() and x['pos'] == pos:
                    if z.startswith('~') and not x['zh'].endswith('('):
                        x['zh'] = ez

# 自动补 base 形式（如 blow 只有 blew/blown）
for k, fam in merged.items():
    fs = {x['form'].lower() for x in fam['forms']}
    if fam['base'].lower() not in fs:
        pos = 'v.'
        for p in ('v.','n.','adj.'):
            if any(x['pos'] == p for x in fam['forms']):
                pos = p
                break
        fam['forms'].insert(0, {'pos': pos, 'form': fam['base'], 'zh': fam['zh']})

result = [fam for fam in merged.values() if len({x['form'].lower() for x in fam['forms']}) >= 2]
result.sort(key=lambda x: x['base'].lower())
print('final families:', len(result))

json.dump({'forms': result}, open(DATA,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('written', DATA)

vocab = json.load(open('backend/app/data/vocab_zhuanshengben.json','r',encoding='utf-8'))
idx = {}
for fam in result:
    for x in fam['forms']:
        idx[x['form'].lower()] = fam['base']
hit = sum(1 for w in vocab if w.get('word','').lower() in idx)
print('vocab coverage: %d/%d = %.1f%%' % (hit, len(vocab), 100.0*hit/len(vocab)))
