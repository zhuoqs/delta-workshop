"""
gamefun66.com - 使用 Playwright 拦截 API 响应（浏览器自动解码 Protobuf）
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape():
    results = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080}
        )
        page = await context.new_page()

        # ========== 方法1: 拦截 API 响应 ==========
        async def on_response(response):
            url = response.url
            if "df.sanyueqi.cn/api" in url:
                try:
                    # 浏览器会自动解码 Protobuf，response.json() 就是解码后的数据
                    data = await response.json()
                    results[url] = data
                    print(f"[RESPONSE 200] {url.split('/api/')[-1][:60]}")
                except Exception as e:
                    # 可能不是 JSON，尝试 text
                    try:
                        text = await response.text()
                        if len(text) < 200:
                            results[url] = {"_text": text}
                            print(f"[RESPONSE OK] {url.split('/api/')[-1][:60]} -> {text[:80]}")
                    except:
                        print(f"[RESPONSE ERROR] {url.split('/api/')[-1][:60]} -> {str(e)[:50]}")

        page.on("response", on_response)

        # ========== 方法2: 注入脚本，在 XHR/fetch 层面拦截数据 ==========
        await page.goto("https://gamefun66.com/", wait_until="domcontentloaded", timeout=30000)

        # 等待一段时间让所有 API 调用完成
        print("Waiting for API calls to complete...")
        await asyncio.sleep(8)

        print(f"\n\n{'='*70}")
        print(f"收集到 {len(results)} 个 API 响应")
        print(f"{'='*70}")

        # 输出每个 API 的数据结构
        for url, data in results.items():
            endpoint = url.split('/api/')[-1]
            print(f"\n--- {endpoint}")
            if isinstance(data, dict):
                print(f"  Keys: {list(data.keys())}")
                # 打印关键内容
                data_str = json.dumps(data, ensure_ascii=False, indent=2)
                print(data_str[:1000])
            else:
                print(f"  Type: {type(data)}")
                print(f"  Value: {str(data)[:200]}")

        # ========== 尝试点击导航到交易行 ==========
        print(f"\n\n{'='*70}")
        print("STEP 2: 点击交易行")
        print(f"{'='*70}")

        # 获取所有链接
        links = await page.query_selector_all("a")
        print(f"找到 {len(links)} 个链接")
        for link in links[:10]:
            href = await link.get_attribute("href")
            text = await link.inner_text()
            if href and ('trade' in href.lower() or '交易' in text):
                print(f"  找到交易链接: {text} -> {href}")

        # 尝试 JS 导航
        await page.evaluate("window.location.hash = '#/trade'")
        await asyncio.sleep(5)

        await page.evaluate("window.location.hash = '#/craft'")
        await asyncio.sleep(5)

        await page.evaluate("window.location.hash = '#/bullet'")
        await asyncio.sleep(5)

        # 再次截图
        await page.screenshot(path="d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_nav.png", full_page=True)
        print(f"\n截图已保存")

        # 保存数据
        output = "d:/workspace/vxkaifa/delta-workshop/data/api_data.json"
        os.makedirs(os.path.dirname(output), exist_ok=True)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"数据已保存: {output}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(scrape())
