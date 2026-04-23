"""
gamefun66.com - 直接调用已知的 API 接口获取数据
"""
import requests
import json
import os

# 已知的 API 基础地址
API_BASE = "https://df.sanyueqi.cn/api/v1/z"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://gamefun66.com/",
    "Origin": "https://gamefun66.com",
    "Accept": "application/json, text/plain, */*",
}

def fetch_api(endpoint, name=""):
    url = f"{API_BASE}/{endpoint}"
    print(f"\n{'='*70}")
    print(f"Fetching: {endpoint} [{name}]")
    print(f"{'='*70}")
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            print(f"Keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
            # 打印数据预览
            data_str = json.dumps(data, ensure_ascii=False, indent=2)
            print(data_str[:2000])
            return data
        else:
            print(f"Error: {resp.text[:500]}")
            return None
    except Exception as e:
        print(f"Exception: {e}")
        return None

def main():
    # 1. 首页数据
    print("\n\n" + "="*70)
    print("第1批: 首页相关接口")
    print("="*70)

    fetch_api("home_page/public_data_list", "首页数据列表")
    fetch_api("system_data/public?type=map_pwd", "地图密码")
    fetch_api("activity/detail", "活动详情")
    fetch_api("config?config_key=pc_web_index_banner", "首页Banner配置")

    # 2. 交易行相关 - 尝试各种可能的接口
    print("\n\n" + "="*70)
    print("第2批: 交易行相关接口")
    print("="*70)

    fetch_api("trade/list", "交易行列表")
    fetch_api("trade/price", "交易价格")
    fetch_api("market/list", "市场列表")
    fetch_api("item/list", "物品列表")
    fetch_api("system_data/public?is_update=true&type=all", "全量系统数据")
    fetch_api("bulletin/list", "公告列表")

    # 3. 特勤处制造相关
    print("\n\n" + "="*70)
    print("第3批: 特勤处制造相关接口")
    print("="*70)

    fetch_api("craft/list", "制造列表")
    fetch_api("craft/recommend", "制造推荐")
    fetch_api("place_recommend/recommend_v3", "场所推荐v3")
    fetch_api("make/list", "制造列表")
    fetch_api("manufacture/list", "制造列表")

    # 4. 搜索物品数据
    print("\n\n" + "="*70)
    print("第4批: 搜索物品数据")
    print("="*70)

    fetch_api("search?q=子弹", "搜索子弹")
    fetch_api("item/search?keyword=子弹", "搜索子弹")
    fetch_api("bullet/list", "子弹列表")
    fetch_api("weapon/list", "武器列表")

    print("\n\n✅ API 探索完成!")

if __name__ == "__main__":
    main()
