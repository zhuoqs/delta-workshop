# -*- coding: utf-8 -*-
"""清洗 gamefun 数据，生成小程序可用的紧凑 JSON"""
import json, os, re

DATA_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'
OUTPUT_DIR = r'd:\workspace\vxkaifa\delta-workshop\data'

def clean_price(s):
    if not s or s in ['--', '-', '']: return 0
    s = str(s).replace(',', '').replace('¥', '').strip()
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
    hm = re.search(r'制造时间[：:]\s*(\d+)', raw)
    hours = int(hm.group(1)) if hm else 0
    name = re.split(r'\n|制造时间', raw)[0].strip()
    return {'name': name, 'hours': hours, 'totalProfit': clean_price(row[2]), 'hourlyProfit': clean_price(row[3])}

def parse_exchange_row(row):
    if not row or len(row) < 2: return None
    lines = row[0].split('\n')
    name = lines[0].strip()
    sub = lines[1].strip() if len(lines) > 1 else ''
    raw = row[0]
    c = '白'
    if '大红' in raw or '金' in sub: c = '大红'
    elif '紫' in raw: c = '紫'
    elif '蓝' in raw: c = '蓝'
    elif '绿' in raw: c = '绿'
    price = clean_price(row[1])
    return {'name': name, 'subType': sub, 'currentPrice': price,
            'todayChange': clean_percent(row[2]), 'change7d': clean_percent(row[3]),
            'change30d': clean_percent(row[4]), 'slotPrice': clean_price(row[5]) if len(row)>5 else price, 'color': c}

with open(DATA_FILE, 'r', encoding='utf-8') as f:
    raw = json.load(f)

# 特勤处去重合并
mf_items = []; seen_mf = set()
for pg in raw.get('manufacture', []):
    for row in pg.get('rows', []):
        item = parse_manufacture_row(row)
        if item and item['name']:
            key = f"{item['name']}_{item['hours']}"
            if key not in seen_mf:
                seen_mf.add(key)
                mf_items.append(item)
mf_items.sort(key=lambda x: x['hourlyProfit'], reverse=True)
with open(os.path.join(OUTPUT_DIR, 'manufacture.json'), 'w', encoding='utf-8') as f:
    json.dump({'updatedAt': raw.get('updatedAt',''), 'totalCount': len(mf_items), 'items': mf_items}, f, ensure_ascii=False, indent=2)
print(f'Manufacture: {len(mf_items)} unique items')

# 交易行去重合并
ex_items = []; seen_ex = set()
for pg in raw.get('exchange', []):
    for row in pg.get('rows', []):
        item = parse_exchange_row(row)
        if item and item['name'] and item['name'] not in seen_ex:
            seen_ex.add(item['name'])
            ex_items.append(item)
ex_items.sort(key=lambda x: x['todayChange'], reverse=True)
ex_compact = {'updatedAt': raw.get('updatedAt',''), 'totalCount': len(ex_items),
    'items': [{'n': i['name'], 'st': i['subType'], 'p': i['currentPrice'], 't': i['todayChange'],
               '7': i['change7d'], '30': i['change30d'], 'sp': i['slotPrice'], 'c': i['color']} for i in ex_items]}
with open(os.path.join(OUTPUT_DIR, 'exchange_compact.json'), 'w', encoding='utf-8') as f:
    json.dump(ex_compact, f, ensure_ascii=False, indent=2)
print(f'Exchange: {len(ex_items)} unique items')

# 子弹自选包
bb_raw = {}
bb_list = raw.get('bulletBag', [])
if bb_list and isinstance(bb_list[0], dict):
    bb_raw = bb_list[0].get('data', {})
bb_result = {}
for level, items in bb_raw.items():
    unique = {}
    for item in items:
        if item['name'] not in unique:
            unique[item['name']] = item
    sorted_items = sorted(unique.values(), key=lambda x: x['totalProfit'], reverse=True)
    bb_result[level] = sorted_items[:5]
with open(os.path.join(OUTPUT_DIR, 'bullet_bag.json'), 'w', encoding='utf-8') as f:
    json.dump({'updatedAt': raw.get('updatedAt',''), 'levels': bb_result}, f, ensure_ascii=False, indent=2)
total_b = sum(len(v) for v in bb_result.values())
print(f'Bullet Bag: {total_b} items across {len(bb_result)} levels')
print('All data cleaned successfully!')
