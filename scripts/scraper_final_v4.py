# -*- coding: utf-8 -*-
"""
gamefun66 Final v4 - BeautifulSoup + page.content() for scrollable tables
"""
import asyncio, datetime, json, os, re, sys
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'
OUT_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'


def clean_price(s):
    if not s or s in ['--', '-', '']:
        return 0
    s = str(s).replace(',', '').replace('¥', '').strip()
    try:
        return int(float(s))
    except:
        return 0


def clean_percent(s):
    if not s or s == '-':
        return 0.0
    s = str(s).replace('%', '').replace('+', '').strip()
    try:
        return float(s)
    except:
        return 0.0


def parse_manufacture_table(html):
    """从完整HTML表格解析特勤处制造数据"""
    items = []
    soup = BeautifulSoup(html, 'lxml')
    tables = soup.find_all('table')
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:
                continue
            # 跳过表头行
            if '物品' in cells[0].get_text():
                continue
            # cells[0] 格式: "M700狙击步枪|制造时间：24小时"
            raw = cells[0].get_text(separator='|', strip=True)
            parts = raw.split('|')
            if len(parts) < 2:
                continue
            name = parts[0].strip()
            time_str = parts[-1].strip()
            hm = re.search(r'(\d+)', time_str)
            if not hm:
                continue
            hours = int(hm.group(1))
            # cells[2] = 总计收益, cells[3] = 小时收益
            total = clean_price(cells[2].get_text(strip=True))
            hourly = clean_price(cells[3].get_text(strip=True))
            if total > 0:
                items.append([f"{name}\n制造时间：{hours}小时", str(hours), str(total), str(hourly), "详情"])
    return items


def parse_exchange_table(html):
    """从完整HTML表格解析交易行数据"""
    items = []
    soup = BeautifulSoup(html, 'lxml')
    tables = soup.find_all('table')
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 5:
                continue
            if '物品' in cells[0].get_text():
                continue
            # cells[0] = "扑克牌-4|收集品", cells[1]=价格, cells[2]=今日涨幅...
            raw = cells[0].get_text(separator='|', strip=True)
            parts = [p.strip() for p in raw.split('|') if p.strip()]
            if len(parts) < 2:
                continue
            name = parts[0]
            sub_type = parts[1]
            current_price = clean_price(cells[1].get_text(strip=True))
            today_change = clean_percent(cells[2].get_text(strip=True))
            d7_change = clean_percent(cells[3].get_text(strip=True))
            d30_change = clean_percent(cells[4].get_text(strip=True))
            slot_price = clean_price(cells[5].get_text(strip=True)) if len(cells) > 5 else current_price
            color = '白'
            if '大红' in name or '大红' in sub_type:
                color = '大红'
            elif '紫' in name or '紫' in sub_type:
                color = '紫'
            elif '蓝' in name or '蓝' in sub_type:
                color = '蓝'
            elif '绿' in name or '绿' in sub_type:
                color = '绿'
            if current_price > 0:
                items.append([f"{name}\n{sub_type}", str(current_price),
                             str(today_change), str(d7_change), str(d30_change),
                             str(slot_price), "详情", color])
    return items


def parse_bullet_bag(html):
    soup = BeautifulSoup(html, 'lxml')
    text = soup.get_text(separator='\n')
    sections = re.split(r'#子弹自选包-收益TOP5', text)
    results = {}
    for sec in sections:
        if not sec.strip():
            continue
        level_match = re.match(r'\s*(\S[^\物品]*?)\s*$', sec.split('物品')[0].strip(), re.DOTALL)
        level = level_match.group(1).strip() if level_match else 'unknown'
        if not level or level == 'unknown':
            first_line = sec.strip().split('\n')[0].strip()
            if first_line:
                level = first_line
        lines = [l.strip() for l in sec.split('\n') if l.strip()]
        i = 0
        while i < len(lines):
            if re.match(r'^\d+$', lines[i]):
                slots = int(lines[i])
                if i + 3 < len(lines):
                    name = lines[i + 1]
                    code = lines[i + 2]
                    profit = clean_price(lines[i + 3])
                    if profit > 0 and name and not name.isdigit() and len(code) < 30:
                        if level not in results:
                            results[level] = []
                        results[level].append({
                            'name': name,
                            'code': code,
                            'slots': slots,
                            'totalProfit': profit
                        })
                        i += 4
                        continue
            i += 1
    return results


async def get_full_html(page):
    await asyncio.sleep(2)
    return await page.content()


async def click_ant_pagination(page, page_num):
    """使用 Ant Design 分页选择器精确点击页码"""
    try:
        li = await page.query_selector(f'li.ant-pagination-item-{page_num}')
        if li:
            await li.click()
            await asyncio.sleep(2)
            return True
    except:
        pass
    return False


async def click_by_text(page, target_text, timeout_ms=5000):
    """点击包含指定文字的可见元素 - 先用 Playwright DOM，再用 JS"""
    # 先尝试 Playwright DOM
    deadline = asyncio.get_event_loop().time() + timeout_ms / 1000
    while asyncio.get_event_loop().time() < deadline:
        try:
            for selector in ['label.ant-radio-wrapper', 'label.ant-segmented-item',
                             'li.ant-select-item', 'li.ant-tabs-tab', 'div.ant-tabs-tab',
                             'li', 'a', 'button', 'view', 'div', 'text', 'span', 'navigator']:
                try:
                    elements = await page.query_selector_all(selector)
                    for el in elements:
                        try:
                            txt = (await el.inner_text()).strip()
                            if txt == target_text:
                                rect = await el.bounding_box()
                                if rect and rect['y'] >= 0 and rect['width'] > 0 and rect['height'] > 0:
                                    await el.click()
                                    await asyncio.sleep(1.5)
                                    return True
                        except:
                            continue
                except:
                    continue
        except:
            pass
        await asyncio.sleep(0.5)

    # 回退: 用 JavaScript 直接点击
    try:
        clicked = await page.evaluate(f'''
            () => {{
                // 尝试 ant-radio-wrapper / ant-segmented-item
                const selectors = [
                    'label.ant-radio-wrapper',
                    'label.ant-segmented-item',
                    '.ant-tabs-tab',
                    'li.ant-select-item'
                ];
                for (const sel of selectors) {{
                    const els = document.querySelectorAll(sel);
                    for (const el of els) {{
                        if (el.textContent.trim() === '{target_text}') {{
                            el.click();
                            return true;
                        }}
                    }}
                }}
                return false;
            }}
        ''')
        if clicked:
            await asyncio.sleep(1.5)
            return True
    except:
        pass
    return False


async def scrape_manufacture_all(page):
    results = []
    await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    html = await get_full_html(page)
    soup = BeautifulSoup(html, 'lxml')
    page_text = soup.get_text()

    level_patterns = ['等级1', '等级2', '等级3', '等级4', '等级5', '创造台', '制药台', '防具台', '工作台', '技术中心']
    found_levels = [lp for lp in level_patterns if lp in page_text]
    print(f'  Found levels: {found_levels}')

    # Scrape default level all pages
    page_num = 1
    prev_sig = ''
    while True:
        html = await get_full_html(page)
        items = parse_manufacture_table(html)
        sig = '|'.join(sorted(set(r[0] for r in items)))
        if items:
            results.append({'page': page_num, 'level': found_levels[0] if found_levels else '等级3',
                          'rows': items, 'success': True})
            print(f'    Page {page_num}: {len(items)} items')
        if sig and sig == prev_sig:
            print(f'    Page {page_num}: duplicate, stopping')
            break
        prev_sig = sig
        page_num += 1
        clicked = await click_ant_pagination(page, page_num)
        if not clicked:
            break
        if page_num > 150:
            break

    # Switch levels
    for level in found_levels[1:]:
        clicked = await click_by_text(page, level)
        if not clicked:
            continue
        await asyncio.sleep(4)
        # 重置到第1页（先点击第1页，再重新开始循环）
        await click_ant_pagination(page, 1)
        await asyncio.sleep(2)
        page_num = 1
        prev_sig = ''
        while True:
            html = await get_full_html(page)
            items = parse_manufacture_table(html)
            sig = '|'.join(sorted(set(r[0] for r in items)))
            if items:
                results.append({'page': page_num, 'level': level,
                              'rows': items, 'success': True})
                print(f'    {level} Page {page_num}: {len(items)} items')
            if sig and sig == prev_sig:
                print(f'    {level} Page {page_num}: duplicate, stopping')
                break
            prev_sig = sig
            page_num += 1
            clicked = await click_ant_pagination(page, page_num)
            if not clicked:
                break
            if page_num > 150:
                break

    return results


async def scrape_exchange_all(page):
    results = []
    await page.goto(f'{URL}/exchange', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    html = await get_full_html(page)
    soup = BeautifulSoup(html, 'lxml')
    page_text = soup.get_text()

    cat_patterns = ['道具', '钥匙', '弹药', '装备', '枪械', '配件']
    found_cats = [cp for cp in cat_patterns if cp in page_text]
    print(f'  Found categories: {found_cats}')

    # All category
    page_num = 1
    prev_sig = ''
    while True:
        html = await get_full_html(page)
        items = parse_exchange_table(html)
        sig = '|'.join(sorted(set(r[0] for r in items)))
        if items:
            results.append({'page': page_num, 'category': 'all',
                          'rows': items, 'success': True})
            print(f'    all Page {page_num}: {len(items)} items')
        if sig and sig == prev_sig:
            print(f'    all Page {page_num}: duplicate, stopping')
            break
        prev_sig = sig
        page_num += 1
        clicked = await click_ant_pagination(page, page_num)
        if not clicked:
            break
        await asyncio.sleep(2)
        if page_num > 150:
            break

    # Switch categories (just first page for each)
    for cat in found_cats:
        clicked = await click_by_text(page, cat)
        if not clicked:
            continue
        await asyncio.sleep(4)
        html = await get_full_html(page)
        items = parse_exchange_table(html)
        if items:
            results.append({'page': 1, 'category': cat,
                          'rows': items, 'success': True})
            print(f'    {cat}: {len(items)} items')

    return results


async def scrape_bullet_bag(page):
    await page.goto(f'{URL}/bulletBag', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(5)
    html = await get_full_html(page)
    bullet_data = parse_bullet_bag(html)
    return [{'text': (await page.inner_text('body'))[:5000], 'data': bullet_data, 'success': True}]


async def main():
    print('=' * 60)
    print('gamefun66 Final Scraper v4')
    print('=' * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('\n[1/3] Scraping manufacture...')
        mf = await scrape_manufacture_all(page)

        print('\n[2/3] Scraping exchange...')
        ex = await scrape_exchange_all(page)

        print('\n[3/3] Scraping bullet bag...')
        bb = await scrape_bullet_bag(page)

        data = {
            'updatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'manufacture': mf,
            'exchange': ex,
            'bulletBag': bb
        }

        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        mf_total = sum(len(pg.get('rows', [])) for pg in mf)
        ex_total = sum(len(pg.get('rows', [])) for pg in ex)
        print(f'\nDone! manufacture={mf_total}, exchange={ex_total}')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
