#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gamefun66 数据清洗脚本
从抓取的原始数据中提取干净的结构化数据，
输出小程序可直接使用的 JSON 文件。
"""
import json
import re
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(SCRIPT_DIR, '..', 'data', 'gamefun_full_data.json')
OUTPUT_DIR = os.path.join(SCRIPT_DIR, '..', 'data')


def clean_price(s):
    """清洗价格字符串，移除逗号，返回整数"""
    if not s or s in ['--', '-', '']:
        return 0
    s = str(s).replace(',', '').replace('¥', '').strip()
    try:
        return int(float(s))
    except:
        return 0


def clean_percent(s):
    """清洗百分比字符串，返回浮点数（如 457.44 表示 +457.44%）"""
    if not s or s == '-':
        return 0.0
    s = str(s).replace('%', '').replace('+', '').strip()
    try:
        return float(s)
    except:
        return 0.0


def clean_name(name_str):
    """清洗物品名称，移除换行符和子类型"""
    if not name_str:
        return ''
    name_str = str(name_str).replace('\n', ' ').strip()
    return name_str


def parse_manufacture_row(row):
    """解析特勤处制造一行数据"""
    if not row or len(row) < 4:
        return None

    # row[0] = "物品名\n制造时间：X小时"
    raw_name = row[0]
    name = clean_name(raw_name)

    # 提取制造时间
    hours_match = re.search(r'制造时间[：:]\s*(\d+)', raw_name)
    hours = int(hours_match.group(1)) if hours_match else 0

    # row[1] = 制造时间(小时)
    # row[2] = 总收益
    # row[3] = 小时收益
    total_profit = clean_price(row[2]) if len(row) > 2 else 0
    hourly_profit = clean_price(row[3]) if len(row) > 3 else 0

    return {
        'name': name,
        'hours': hours,
        'totalProfit': total_profit,
        'hourlyProfit': hourly_profit
    }


def parse_exchange_row(row):
    """解析交易行一行数据"""
    if not row or len(row) < 2:
        return None

    # row[0] = "物品名\n子类型"
    raw_name = row[0]
    lines = raw_name.split('\n')
    name = lines[0].strip() if lines else clean_name(raw_name)
    sub_type = lines[1].strip() if len(lines) > 1 else ''

    # row[1] = 当前价格
    # row[2] = 今日涨幅
    # row[3] = 7日涨幅
    # row[4] = 30日涨幅
    # row[5] = 单格价格
    current_price = clean_price(row[1]) if len(row) > 1 else 0
    today_change = clean_percent(row[2]) if len(row) > 2 else 0
    change_7d = clean_percent(row[3]) if len(row) > 3 else 0
    change_30d = clean_percent(row[4]) if len(row) > 4 else 0
    slot_price = clean_price(row[5]) if len(row) > 5 else current_price

    # 判断颜色等级
    color = '白'
    if '大红' in raw_name or '金' in sub_type:
        color = '大红'
    elif '紫' in raw_name:
        color = '紫'
    elif '蓝' in raw_name:
        color = '蓝'
    elif '绿' in raw_name:
        color = '绿'

    return {
        'name': name,
        'subType': sub_type,
        'currentPrice': current_price,
        'todayChange': today_change,
        'change7d': change_7d,
        'change30d': change_30d,
        'slotPrice': slot_price,
        'color': color
    }


def parse_bullet_bag_text(text):
    """解析子弹自选包文本数据"""
    if not text:
        return {}

    result = {}
    sections = re.split(r'#子弹自选包-收益TOP5', text)
    for section in sections:
        if not section.strip():
            continue

        # 提取等级标题
        level_match = re.match(r'\s*(\S.*?)\s*物品', section)
        if not level_match:
            continue
        level = level_match.group(1).strip()

        items = []
        # 匹配行: 物品名 code 总收益
        # 格式: "物品名\ncode\n总收益"
        lines = [l.strip() for l in section.split('\n') if l.strip()]
        i = 0
        while i < len(lines):
            line = lines[i]
            # 跳过表头
            if '物品' in line and '总收益' in line:
                i += 1
                continue
            if '名称' in line or '等级' in line or level in line:
                i += 1
                continue

            # 尝试匹配物品行
            # 物品名格式: 5.7x28mm SS193 或 .45 ACP FMJ
            if i + 2 < len(lines):
                item_name = lines[i].strip()
                item_code = lines[i + 1].strip()
                total_profit_str = lines[i + 2].strip()

                # item_code 应该像 ammo.45, ammo5.7x28 这样
                if item_code and not item_code.isdigit() and len(item_code) < 30:
                    total_profit = clean_price(total_profit_str)
                    if total_profit > 0:
                        items.append({
                            'name': item_name,
                            'code': item_code,
                            'totalProfit': total_profit
                        })
                        i += 3
                        continue
            i += 1

        if items:
            result[level] = items

    return result


def main():
    print('=' * 60)
    print('gamefun66 数据清洗脚本')
    print('=' * 60)

    # 加载原始数据
    if not os.path.exists(DATA_FILE):
        print(f'❌ 错误：找不到数据文件 {DATA_FILE}')
        print('请先运行 scraper.py 抓取数据')
        return

    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ===== 1. 处理特勤处制造数据 =====
    print('\n[1/3] 处理特勤处制造数据...')
    manufacture_pages = raw_data.get('manufacture', [])
    manufacture_items = []

    # 去重：按物品名+制造时间组合去重
    seen = set()
    for page_data in manufacture_pages:
        rows = page_data.get('rows', [])
        for row in rows:
            item = parse_manufacture_row(row)
            if not item:
                continue
            key = f"{item['name']}_{item['hours']}"
            if key not in seen:
                seen.add(key)
                manufacture_items.append(item)

    # 按小时收益排序
    manufacture_items.sort(key=lambda x: x['hourlyProfit'], reverse=True)

    manufacture_output = {
        'updatedAt': raw_data.get('updatedAt', ''),
        'totalCount': len(manufacture_items),
        'items': manufacture_items
    }

    manufacture_file = os.path.join(OUTPUT_DIR, 'manufacture.json')
    with open(manufacture_file, 'w', encoding='utf-8') as f:
        json.dump(manufacture_output, f, ensure_ascii=False, indent=2)
    print(f'✅ 特勤处制造：{len(manufacture_items)} 条物品 → {manufacture_file}')

    # ===== 2. 处理交易行数据 =====
    print('\n[2/3] 处理交易行数据...')
    exchange_pages = raw_data.get('exchange', [])
    exchange_items = []

    # 去重
    seen_exchange = set()
    for page_data in exchange_pages:
        rows = page_data.get('rows', [])
        for row in rows:
            item = parse_exchange_row(row)
            if not item:
                continue
            key = item['name']
            if key not in seen_exchange:
                seen_exchange.add(key)
                exchange_items.append(item)

    # 按今日涨幅排序
    exchange_items.sort(key=lambda x: x['todayChange'], reverse=True)

    # 生成搜索索引
    def build_search_index(items):
        """为物品名和子类型建立搜索索引"""
        index = {}
        for item in items:
            # 全拼首字母
            name = item['name']
            key = name.lower()
            # 简单匹配：取连续中文字符或连续英文单词
            chars = re.findall(r'[\u4e00-\u9fff]+|\w+', name)
            for char in chars:
                if len(char) >= 2:
                    if char not in index:
                        index[char] = []
                    index[char].append(item['name'])
        return index

    search_index = build_search_index(exchange_items)

    exchange_output = {
        'updatedAt': raw_data.get('updatedAt', ''),
        'totalCount': len(exchange_items),
        'items': exchange_items,
        'searchIndex': search_index
    }

    exchange_file = os.path.join(OUTPUT_DIR, 'exchange.json')
    with open(exchange_file, 'w', encoding='utf-8') as f:
        json.dump(exchange_output, f, ensure_ascii=False, indent=2)
    print(f'✅ 交易行：{len(exchange_items)} 条物品 → {exchange_file}')

    # ===== 3. 处理子弹自选包数据 =====
    print('\n[3/3] 处理子弹自选包数据...')
    bullet_bag_texts = raw_data.get('bulletBag', [])
    bullet_bag_data = {}

    for bb in bullet_bag_texts:
        text = bb.get('text', '') if isinstance(bb, dict) else str(bb)
        parsed = parse_bullet_bag_text(text)
        for level, items in parsed.items():
            if level not in bullet_bag_data:
                bullet_bag_data[level] = []
            bullet_bag_data[level].extend(items)

    # 去重并排序
    for level in bullet_bag_data:
        seen_b = set()
        unique = []
        for item in bullet_bag_data[level]:
            if item['name'] not in seen_b:
                seen_b.add(item['name'])
                unique.append(item)
        bullet_bag_data[level] = sorted(unique, key=lambda x: x['totalProfit'], reverse=True)

    bullet_output = {
        'updatedAt': raw_data.get('updatedAt', ''),
        'levels': bullet_bag_data
    }

    bullet_file = os.path.join(OUTPUT_DIR, 'bullet_bag.json')
    with open(bullet_file, 'w', encoding='utf-8') as f:
        json.dump(bullet_output, f, ensure_ascii=False, indent=2)

    total_bullets = sum(len(v) for v in bullet_bag_data.values())
    print(f'✅ 子弹自选包：{total_bullets} 条物品 → {bullet_file}')

    # ===== 4. 生成合并数据文件 =====
    print('\n[4/4] 生成小程序数据文件...')

    # 生成 exchange_compact.json（仅含搜索用的基本信息，减少体积）
    exchange_compact = {
        'updatedAt': exchange_output['updatedAt'],
        'totalCount': len(exchange_items),
        'items': [
            {
                'n': item['name'],
                'st': item['subType'],
                'p': item['currentPrice'],
                't': item['todayChange'],
                '7': item['change7d'],
                '30': item['change30d'],
                'sp': item['slotPrice'],
                'c': item['color']
            }
            for item in exchange_items
        ]
    }

    compact_file = os.path.join(OUTPUT_DIR, 'exchange_compact.json')
    with open(compact_file, 'w', encoding='utf-8') as f:
        json.dump(exchange_compact, f, ensure_ascii=False, indent=2)
    print(f'✅ 交易行精简版：{len(exchange_items)} 条 → {compact_file}')

    # ===== 总结 =====
    print('\n' + '=' * 60)
    print('数据清洗完成！')
    print('=' * 60)
    print(f'  特勤处制造: {len(manufacture_items)} 条')
    print(f'  交易行物品: {len(exchange_items)} 条')
    print(f'  子弹自选包: {total_bullets} 条')
    print(f'\n数据目录: {OUTPUT_DIR}')
    print('=' * 60)


if __name__ == '__main__':
    main()
