# -*- coding: utf-8 -*-
import json

with open(r'd:\workspace\vxkaifa\delta-workshop\data\manufacture.json', encoding='utf-8') as f:
    m = json.load(f)
with open(r'd:\workspace\vxkaifa\delta-workshop\data\exchange_compact.json', encoding='utf-8') as f:
    e = json.load(f)
with open(r'd:\workspace\vxkaifa\delta-workshop\data\bullet_bag.json', encoding='utf-8') as f:
    b = json.load(f)

print('特勤处制造:', m['totalCount'], '条, 更新:', m['updatedAt'])
print('交易行:', e['totalCount'], '条, 更新:', e['updatedAt'])
print('子弹自选包:', len(b['levels']), '个等级, 更新:', b['updatedAt'])
print('\n制造TOP3 (按小时收益):')
for i in m['items'][:3]:
    print(' ', i['name'], i['hours'], 'h', '+' + str(i['hourlyProfit']) + '/时')
print('\n交易行TOP3 (今日涨幅):')
for i in e['items'][:3]:
    print(' ', i['n'], '[' + i['st'] + ']', 'Y' + str(i['p']), str(i['t']) + '%')
