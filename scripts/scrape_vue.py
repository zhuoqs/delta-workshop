# -*- coding: utf-8 -*-
"""
gamefun66 Vue数据直接读取版
通过JS直接访问Vue组件实例获取数据，绕过DOM解析问题
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'
OUT_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'


async def get_vue_data(page, path):
    """通过JS获取Vue组件中的数据"""
    js = f'''
    () => {{
        try {{
            // 尝试通过 __vue_app__ 获取
            const app = document.querySelector('#app').__vue_app__;
            if (app) {{
                // 遍历所有组件实例
                const getAllComponents = (instance) => {{
                    const results = [];
                    if (!instance) return results;
                    if (instance._data) results.push(instance._data);
                    if (instance.setupState) results.push(instance.setupState);
                    if (instance.proxy) results.push(instance.proxy);
                    if (instance.subTree) {{
                        const traverse = (node) => {{
                            if (!node) return;
                            if (node.component) {{
                                const d = node.component.setupState || node.component._data || node.component.proxy;
                                if (d) results.push(d);
                            }}
                            if (node.children) {{
                                node.children.forEach(traverse);
                            }}
                        }};
                        traverse(node.subTree);
                    }}
                    return results;
                }};
                return JSON.stringify({{'app': true, 'instances': getAllComponents(app._instance)}});
            }}

            // 尝试通过 __vue__ 获取
            const vueEl = document.querySelector('[data-v-app], #app > *');
            if (vueEl && vueEl.__vue__) {{
                return JSON.stringify({{'vue': true, 'data': vueEl.__vue__.$data}});
            }}

            // 最后: 尝试通过Pinia/Vuex store
            if (window.__pinia__) {{
                const stores = [];
                window.__pinia__._s.forEach((store, key) => {{
                    stores.push({{key, state: store.$state}});
                }});
                return JSON.stringify({{'pinia': stores}});
            }}

            if (window.$store) {{
                return JSON.stringify({{'vuex': window.$store.state}});
            }}

            return JSON.stringify({{'error': 'no vue found'}});
        }} catch(e) {{
            return JSON.stringify({{'error': e.message}});
        }}
    }}
    '''
    return await page.evaluate(js)


async def get_network_data(page, url_pattern):
    """拦截网络请求数据"""
    data = {}
    async def handle_response(response):
        if url_pattern in response.url and 'protobuf' not in response.url.lower():
            try:
                body = await response.body()
                text = body.decode('utf-8', errors='replace')
                data['url'] = response.url
                data['body'] = text[:5000]
            except:
                pass
    page.on('response', handle_response)
    return data


async def scrape_manufacture(page):
    """抓取特勤处制造 - 使用文本+截图诊断"""
    results = []
    await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(5)

    # 获取完整文本
    text = await page.inner_text('body')

    # 尝试找表格
    # 查找所有包含数字的表格行
    lines = text.split('\n')
    print(f'  Total text lines: {len(lines)}')
    print(f'  Last 100 chars: {repr(text[-200:])}')

    # 截图看看
    await page.screenshot(path=r'd:\workspace\vxkaifa\delta-workshop\screenshots\manufacture_debug.png', full_page=True)
    print('  Screenshot saved: manufacture_debug.png')

    # 尝试直接通过evaluate执行筛选
    try:
        result = await page.evaluate('''async () => {
            // 尝试找等级tab
            const views = Array.from(document.querySelectorAll('view'));
            const tabs = views.filter(v => v.innerText.trim().match(/等级[1-5]|制药台|防具台|创造台/)).map(v => v.innerText.trim());
            return { tabs, viewCount: views.length };
        }''')
        print(f'  DOM tabs: {result}')
    except Exception as e:
        print(f'  DOM eval error: {e}')

    # 直接解析已知格式
    import re
    # 匹配: 物品名 + 制造时间 + 数字 + 数字
    pattern = re.compile(r'([^\n]+?)\s*制造时间[:：]\s*(\d+)\s*\n\s*(\d+)\s*\n\s*([\d,]+)\s*\n\s*([\d,]+)', re.MULTILINE)
    matches = pattern.findall(text)
    print(f'  Regex matches: {len(matches)}')

    for m in matches:
        name = m[0].replace('\n', ' ').strip()
        hours = int(m[1])
        total = int(m[2].replace(',', ''))
        hourly = int(m[3].replace(',', ''))
        results.append([f"{name}\n制造时间：{hours}小时", str(hours), str(total), str(hourly), "详情"])

    return results


async def scrape_exchange(page):
    """抓取交易行"""
    results = []
    await page.goto(f'{URL}/exchange', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(5)

    text = await page.inner_text('body')

    # 截图
    await page.screenshot(path=r'd:\workspace\vxkaifa\delta-workshop\screenshots\exchange_debug.png', full_page=True)
    print('  Screenshot saved: exchange_debug.png')

    import re
    # 格式: 物品名\n子类型\n价格\n涨幅%\n涨幅%\n涨幅%\n单格价格
    # 价格行特征: 纯数字（可能带逗号）
    pattern = re.compile(r'([^\n]+)\n([^\n]+)\n([\d,]+)\n([-%\d.]+%?)\n([-%\d.]+%?)\n([-%\d.]+%?)\n([\d,]+)', re.MULTILINE)
    matches = pattern.findall(text)
    print(f'  Exchange regex matches: {len(matches)}')

    for m in matches:
        name = m[0].strip()
        sub = m[1].strip()
        price = m[2]
        today = m[3]
        d7 = m[4]
        d30 = m[5]
        slot = m[6]
        results.append([f"{name}\n{sub}", price, today, d7, d30, slot, "详情"])

    return results


async def scrape_bullet(page):
    """抓取子弹自选包"""
    await page.goto(f'{URL}/bulletBag', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(5)
    text = await page.inner_text('body')
    await page.screenshot(path=r'd:\workspace\vxkaifa\delta-workshop\screenshots\bullet_debug.png', full_page=True)
    return text


async def main():
    print('=' * 60)
    print('gamefun66 Vue Data Scraper')
    print('=' * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('\n[1/3] Scraping manufacture...')
        mf_rows = await scrape_manufacture(page)
        print(f'  Total manufacture items: {len(mf_rows)}')

        print('\n[2/3] Scraping exchange...')
        ex_rows = await scrape_exchange(page)
        print(f'  Total exchange items: {len(ex_rows)}')

        print('\n[3/3] Scraping bullet bag...')
        bb_text = await scrape_bullet(page)
        print(f'  Bullet text length: {len(bb_text)} chars')

        import datetime
        data = {
            'updatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'manufacture': [{'page': 1, 'level': 'all', 'rows': mf_rows, 'success': True}] if mf_rows else [],
            'exchange': [{'page': 1, 'category': 'all', 'rows': ex_rows, 'success': True}] if ex_rows else [],
            'bulletBag': [{'text': bb_text, 'success': True}] if bb_text else []
        }

        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f'\nDone! mf={len(mf_rows)}, ex={len(ex_rows)}')
        print(f'Saved: {OUT_FILE}')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
