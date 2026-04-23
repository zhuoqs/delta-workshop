# -*- coding: utf-8 -*-
import json, os, re, sys

# 强制UTF-8输出
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

DATA_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'
OUTPUT_DIR = r'd:\workspace\vxkaifa\delta-workshop\data'

def clean_price(s):
    if not s or s in ['--', '-', '']: return 0
    s = str(s).replace(',', '').replace('Y', '').strip()
    try: return int(float(s))
    except: return 0

def clean_percent(s):
    if not s or s == '-': return 0.0
    s = str(s).replace('%', '').replace('+', '').strip()
    try: return float(s)
    except: return 0.0

def parse_manufacture_row(row):
    if not row or len(row) < 4: return None
    raw = row[0]
    name = str(raw).replace('\n', ' ').strip()
    hm = re.search(r'\u5236\u9020\u65f6\u95f4[：:]\s*(\d+)', raw)
    hours = int(hm.group(1)) if hm else 0
    return {'name': name, 'hours': hours, 'totalProfit': clean_price(row[2]), 'hourlyProfit': clean_price(row[3])}

def parse_exchange_row(row):
    if not row or len(row) < 2: return None
    lines = row[0].split('\n')
    name = lines[0].strip()
    sub = lines[1].strip() if len(lines) > 1 else ''
    raw = row[0]
    c = 'white'
    if '\u5927\u7ea2' in raw or '\u91d1' in sub: c = 'red'
    elif '\u7d2b' in raw: c = 'purple'
    elif '\u84dd' in raw: c = 'blue'
    elif '\u7eff' in raw: c = 'green'
    return {'name': name, 'subType': sub, 'currentPrice': clean_price(row[1]), 'todayChange': clean_percent(row[2]), 'change7d': clean_percent(row[3]), 'change30d': clean_percent(row[4]), 'slotPrice': clean_price(row[5]) if len(row)>5 else clean_price(row[1]), 'color': c}

print('Loading data...')
with open(DATA_FILE, 'r', encoding='utf-8') as f:
    raw = json.load(f)

# 1. 特勤处制造
mf_items = []
seen_mf = set()
for pg in raw.get('manufacture', []):
    for row in pg.get('rows', []):
        item = parse_manufacture_row(row)
        if item and item['name'] and '{}_{}'.format(item['name'], item['hours']) not in seen_mf:
            seen_mf.add('{}_{}'.format(item['name'], item['hours']))
            mf_items.append(item)
mf_items.sort(key=lambda x: x['hourlyProfit'], reverse=True)
with open(os.path.join(OUTPUT_DIR, 'manufacture.json'), 'w', encoding='utf-8') as f:
    json.dump({'updatedAt': raw.get('updatedAt',''), 'totalCount': len(mf_items), 'items': mf_items}, f, ensure_ascii=False, indent=2)
print('[OK] manufacture:', len(mf_items), 'items')

# 2. 交易行
ex_items = []
seen_ex = set()
for pg in raw.get('exchange', []):
    for row in pg.get('rows', []):
        item = parse_exchange_row(row)
        if item and item['name'] and item['name'] not in seen_ex:
            seen_ex.add(item['name'])
            ex_items.append(item)
ex_items.sort(key=lambda x: x['todayChange'], reverse=True)
ex_compact = {'updatedAt': raw.get('updatedAt',''), 'totalCount': len(ex_items), 'items': [{'n': i['name'], 'st': i['subType'], 'p': i['currentPrice'], 't': i['todayChange'], '7': i['change7d'], '30': i['change30d'], 'sp': i['slotPrice'], 'c': i['color']} for i in ex_items]}
with open(os.path.join(OUTPUT_DIR, 'exchange_compact.json'), 'w', encoding='utf-8') as f:
    json.dump(ex_compact, f, ensure_ascii=False, indent=2)
print('[OK] exchange:', len(ex_items), 'items')

# 3. 子弹自选包
bb_result = {}
for bb_text in raw.get('bulletBag', []):
    text = bb_text.get('text','') if isinstance(bb_text,dict) else str(bb_text)
    sections = re.split(r'#\u5b50\u5f39\u81ea\u9009\u5305-\u6536\u76caTOP5', text)
    for sec in sections:
        if not sec.strip(): continue
        # 提取等级
        parts = sec.split('\u7269\u54c1')
        level = 'unknown'
        if parts:
            m = re.match(r'\s*(\S.+)', parts[0])
            if m: level = m.group(1).strip()
        lines = [l.strip() for l in sec.split('\n') if l.strip()]
        i = 0
        while i < len(lines):
            if i+2 < len(lines):
                nm, code, tp = lines[i], lines[i+1], lines[i+2]
                if code and not code.isdigit() and len(code) < 30:
                    p = clean_price(tp)
                    if p > 0:
                        if level not in bb_result: bb_result[level] = []
                        bb_result[level].append({'name': nm, 'code': code, 'totalProfit': p})
                        i += 3
                        continue
            i += 1

for lv in bb_result:
    seen_b = set(); unique = []
    for item in bb_result[lv]:
        if item['name'] not in seen_b:
            seen_b.add(item['name'])
            unique.append(item)
    bb_result[lv] = sorted(unique, key=lambda x: x['totalProfit'], reverse=True)

with open(os.path.join(OUTPUT_DIR, 'bullet_bag.json'), 'w', encoding='utf-8') as f:
    json.dump({'updatedAt': raw.get('updatedAt',''), 'levels': bb_result}, f, ensure_ascii=False, indent=2)
total_b = sum(len(v) for v in bb_result.values())
print('[OK] bullet_bag:', total_b, 'items')
print('All done!')
