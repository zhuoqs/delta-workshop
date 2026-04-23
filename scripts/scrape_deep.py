"""
gamefun66.com 数据抓取脚本 - 深度版本
抓取交易行和特勤处制造的完整数据
"""
import asyncio
import json
import os
import re
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def deep_scrape():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080}
        )
        page = await context.new_page()

        all_api_data = {}

        # 拦截所有 API 响应并保存
        async def handle_response(response):
            url = response.url
            if "df.sanyueqi.cn/api" in url or "/api" in url:
                try:
                    data = await response.json()
                    all_api_data[url] = data
                except:
                    try:
                        text = await response.text()
                        all_api_data[url] = {"_text": text[:500]}
                    except:
                        pass

        page.on("response", handle_response)

        print("=" * 70)
        print("STEP 1: 访问首页，收集所有 API 请求...")
        print("=" * 70)

        await page.goto("https://gamefun66.com/", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)

        print(f"\n已收集到 {len(all_api_data)} 个 API 响应\n")

        # 查找并点击"交易行"菜单
        print("=" * 70)
        print("STEP 2: 点击交易行页面...")
        print("=" * 70)

        # 尝试多种选择器来找到交易行链接
        selectors = [
            "text=交易行",
            "a[href*=trade]",
            "[class*=trade]",
            "[data-v-*]:has-text('交易行')",
        ]

        trade_clicked = False
        for selector in selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    await element.click()
                    print(f"  点击成功: {selector}")
                    trade_clicked = True
                    await asyncio.sleep(3)  # 等待页面加载
                    break
            except Exception as e:
                print(f"  选择器 {selector} 失败: {str(e)[:50]}")

        if not trade_clicked:
            # 尝试直接导航
            try:
                await page.goto("https://gamefun66.com/trade", wait_until="networkidle", timeout=15000)
                await asyncio.sleep(3)
                print("  直接导航到 /trade")
            except:
                pass

        print(f"\n交易行页面收集到 {len(all_api_data)} 个 API 响应\n")

        # 查找并点击"特勤处制造"菜单
        print("=" * 70)
        print("STEP 3: 点击特勤处制造页面...")
        print("=" * 70)

        selectors = [
            "text=特勤处制造",
            "a[href*=craft]",
            "a[href*=make]",
            "[class*=craft]",
        ]

        craft_clicked = False
        for selector in selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    await element.click()
                    print(f"  点击成功: {selector}")
                    craft_clicked = True
                    await asyncio.sleep(3)
                    break
            except Exception as e:
                print(f"  选择器 {selector} 失败: {str(e)[:50]}")

        if not craft_clicked:
            try:
                await page.goto("https://gamefun66.com/craft", wait_until="networkidle", timeout=15000)
                await asyncio.sleep(3)
                print("  直接导航到 /craft")
            except:
                pass

        print(f"\n特勤处页面收集到 {len(all_api_data)} 个 API 响应\n")

        # 输出所有收集到的 API 数据
        print("=" * 70)
        print(f"📡 共收集到 {len(all_api_data)} 个 API 响应")
        print("=" * 70)

        for url, data in all_api_data.items():
            print(f"\n--- API: {url}")
            # 只打印前300字符
            data_str = json.dumps(data, ensure_ascii=False, indent=2)
            print(data_str[:500])
            if len(data_str) > 500:
                print("  ...")

        # 保存完整数据到文件
        output_file = "d:/workspace/vxkaifa/delta-workshop/data/gamefun_api_data.json"
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_api_data, f, ensure_ascii=False, indent=2)
        print(f"\n\n💾 完整数据已保存: {output_file}")

        # 截图
        await page.screenshot(path="d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_full.png", full_page=True)
        print("📸 截图已保存")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(deep_scrape())
