"""
gamefun66.com 数据抓取脚本
使用 Playwright 自动化浏览器抓取
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

# 设置浏览器路径
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape_gamefun():
    """抓取 gamefun66.com 的交易行和特勤处制造数据"""
    async with async_playwright() as p:
        # 启动 Chromium 浏览器
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            # 模拟真实浏览器环境
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080}
        )
        page = await context.new_page()

        # 拦截所有网络请求，找出 API 调用
        api_requests = []
        page.on("response", lambda response: api_requests.append({
            "url": response.url,
            "status": response.status,
            "headers": dict(response.headers)
        }) if "/api" in response.url or "api.gamefun" in response.url else None)

        print("=" * 60)
        print("正在访问 gamefun66.com ...")
        print("=" * 60)

        try:
            # 打开网站，等待 JS 加载完成
            await page.goto("https://gamefun66.com/", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)  # 等待 Vue 渲染完成

            print("\n✅ 网站加载成功！")
            print(f"   页面标题: {await page.title()}")

            # 获取页面上所有可见文本
            content = await page.inner_text("body")
            print(f"   页面内容长度: {len(content)} 字符")

            # 等待页面中的主要元素加载
            try:
                await page.wait_for_selector("*", timeout=5000)
                print("   页面元素加载完成")
            except:
                pass

            # 打印拦截到的 API 请求
            print("\n" + "=" * 60)
            print("📡 拦截到的 API 请求：")
            print("=" * 60)

            for req in api_requests[:20]:  # 最多显示 20 个
                print(f"  [{req['status']}] {req['url'][:100]}")

            if not api_requests:
                print("  未拦截到 API 请求，可能是 SPA 动态加载")

            # 尝试获取页面渲染后的完整 HTML
            print("\n" + "=" * 60)
            print("📄 页面渲染后的关键内容：")
            print("=" * 60)

            # 查找所有可见的导航菜单或功能入口
            try:
                # 查找包含特定关键词的元素
                keywords = ["交易", "特勤处", "制造", "子弹", "价格", "trade", "craft"]
                for kw in keywords:
                    elements = await page.query_selector_all(f"text={kw}")
                    if elements:
                        print(f"\n找到包含 '{kw}' 的元素：")
                        for el in elements[:3]:
                            text = await el.inner_text()
                            print(f"  - {text[:50]}")
            except Exception as e:
                print(f"  查找元素时出错: {e}")

            # 截图保存
            screenshot_path = "d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun66.png"
            os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
            await page.screenshot(path=screenshot_path, full_page=True)
            print(f"\n📸 截图已保存: {screenshot_path}")

        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            # 即使出错也尝试保存截图
            try:
                await page.screenshot(path="d:/workspace/vxkaifa/delta-workshop/screenshots/error.png")
            except:
                pass

        finally:
            await browser.close()

        return api_requests

if __name__ == "__main__":
    print("🚀 启动 Playwright 抓取...")
    print()
    requests = asyncio.run(scrape_gamefun())
    print("\n" + "=" * 60)
    print("✅ 抓取完成！")
    print("=" * 60)
