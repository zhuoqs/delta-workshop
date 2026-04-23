"""
gamefun66.com - 点击导航到各模块，获取完整数据
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape_by_click():
    all_data = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 3000}
        )
        page = await context.new_page()

        # 加载首页
        print("Loading gamefun66.com...")
        await page.goto("https://gamefun66.com/", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(8)
        print("Page loaded!")

        # 获取所有导航链接的 href
        print("\n导航链接列表:")
        links = await page.query_selector_all("a")
        nav_items = []
        for link in links:
            href = await link.get_attribute("href")
            text = (await link.inner_text()).strip()
            if href and text:
                nav_items.append({"text": text, "href": href})
                print(f"  [{text}] -> {href}")

        # 尝试点击各模块
        click_targets = [
            ("特勤处制造", "text=特勤处制造"),
            ("交易行", "text=交易行"),
            ("S9赛季任务", "text=S9赛季任务"),
            ("改枪方案", "text=改枪方案"),
            ("昨日子弹收益", "text=昨日子弹收益"),
            ("子弹自选包", "text=子弹自选包"),
            ("舔包模拟器", "text=舔包模拟器"),
        ]

        for name, selector in click_targets:
            print(f"\n\n{'='*70}")
            print(f"点击: {name}")
            print(f"{'='*70}")

            try:
                # 回到首页先
                await page.goto("https://gamefun66.com/", wait_until="networkidle", timeout=15000)
                await asyncio.sleep(5)

                # 找到并点击元素
                element = await page.query_selector(selector)
                if element:
                    await element.scroll_into_view_if_needed()
                    await asyncio.sleep(1)
                    await element.click()
                    print(f"  点击成功: {selector}")
                    await asyncio.sleep(6)  # 等待页面切换

                    # 获取当前 URL
                    url = page.url
                    print(f"  当前 URL: {url}")

                    # 获取页面文本
                    text = await page.inner_text("body")
                    print(f"\n  页面文本（前2000字符）:")
                    print(text[:2000])

                    all_data[name] = {
                        "selector": selector,
                        "url": url,
                        "text": text
                    }

                    # 截图
                    safe = name.replace("/", "_").replace(" ", "_")
                    await page.screenshot(
                        path=f"d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_click_{safe}.png",
                        full_page=True
                    )
                    print(f"  截图已保存")
                else:
                    print(f"  未找到元素: {selector}")

            except Exception as e:
                print(f"  Error: {e}")

        await browser.close()

    # 保存数据
    output = "d:/workspace/vxkaifa/delta-workshop/data/click_nav_data.json"
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    print(f"\n\n{'='*70}")
    print(f"数据已保存: {output}")
    print(f"{'='*70}")

if __name__ == "__main__":
    asyncio.run(scrape_by_click())
