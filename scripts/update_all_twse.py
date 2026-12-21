#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全市場台股（上市 TWSE + 上櫃 TPEx）每日公開資料更新腳本
-----------------------------------------------------------------
合規與安全說明：
1. 僅使用臺灣證券交易所 (TWSE) 與證券櫃檯買賣中心 (TPEx) 官方公開免費 OpenAPI。
2. 不繞過任何驗證、不使用未授權爬蟲、不經手任何資金或個資。
3. 所有資料僅供教學研究與個人篩選參考，不構成任何投資建議。
4. 內建請求逾時 (timeout)、錯誤處理與禮貌間隔 (time.sleep)，不會造成官方伺服器負擔。
"""

import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DETAIL_DIR = os.path.join(DATA_DIR, "detail")
TW_TZ = timezone(timedelta(hours=8))

HEADERS = {
    "User-Agent": "TWSE-Radar-Educational-Tool/1.0 (+https://github.com/)"
}

def fetch_json(url, timeout=20, retries=2):
    """安全抓取官方 OpenAPI JSON 資料，含逾時與重試機制。"""
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw)
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            print(f"[警告] 讀取失敗 ({attempt+1}/{retries+1}) {url}: {e}")
            if attempt < retries:
                time.sleep(2)
    return None

def safe_float(val, default=None):
    if val is None:
        return default
    s = str(val).replace(",", "").replace("%", "").strip()
    if s in ("", "-", "--", "N/A", "NaN", "null"):
        return default
    try:
        return float(s)
    except ValueError:
        return default

def is_normal_stock(code):
    """僅保留一般普通股（4 碼數字），排除權證、受益憑證等非普通股商品。"""
    return isinstance(code, str) and len(code) == 4 and code.isdigit()

def main():
    os.makedirs(DETAIL_DIR, exist_ok=True)
    now_str = datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M:%S")
    stocks = {}

    # 1) 上市 (TWSE) 每日收盤行情
    print("正在讀取 TWSE 上市每日收盤行情...")
    twse_day = fetch_json("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL")
    if isinstance(twse_day, list):
        for row in twse_day:
            code = str(row.get("Code", "")).strip()
            if not is_normal_stock(code):
                continue
            price = safe_float(row.get("ClosingPrice"))
            if price is None or price <= 0:
                continue
            stocks[code] = {
                "code": code,
                "name": str(row.get("Name", "")).strip(),
                "market": "上市",
                "price": price,
                "volume": int(safe_float(row.get("TradeVolume"), 0) or 0),
                "change": safe_float(row.get("Change"), 0.0),
                "pb": None,
                "pe": None,
                "yieldPct": None,
            }
    time.sleep(1.0)

    # 2) 上市 (TWSE) 本益比、殖利率及股價淨值比
    print("正在讀取 TWSE 上市 P/E、殖利率與 P/B...")
    twse_val = fetch_json("https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL")
    if isinstance(twse_val, list):
        for row in twse_val:
            code = str(row.get("Code", "")).strip()
            if code in stocks:
                stocks[code]["pe"] = safe_float(row.get("PEratio"))
                stocks[code]["yieldPct"] = safe_float(row.get("DividendYield"))
                stocks[code]["pb"] = safe_float(row.get("PBratio"))
    time.sleep(1.0)

    # 3) 上櫃 (TPEx) 每日收盤行情
    print("正在讀取 TPEx 上櫃每日收盤行情...")
    tpex_day = fetch_json("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes")
    if isinstance(tpex_day, list):
        for row in tpex_day:
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            if not is_normal_stock(code):
                continue
            price = safe_float(row.get("Close"))
            if price is None or price <= 0:
                continue
            stocks[code] = {
                "code": code,
                "name": str(row.get("CompanyName", "")).strip(),
                "market": "上櫃",
                "price": price,
                "volume": int(safe_float(row.get("TradingShares"), 0) or 0),
                "change": safe_float(row.get("Change"), 0.0),
                "pb": None,
                "pe": None,
                "yieldPct": None,
            }
    time.sleep(1.0)

    # 4) 上櫃 (TPEx) 本益比、殖利率及股價淨值比
    print("正在讀取 TPEx 上櫃 P/E、殖利率與 P/B...")
    tpex_val = fetch_json("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis")
    if isinstance(tpex_val, list):
        for row in tpex_val:
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            if code in stocks:
                stocks[code]["pe"] = safe_float(row.get("PriceEarningRatio"))
                stocks[code]["yieldPct"] = safe_float(row.get("YieldRatio"))
                stocks[code]["pb"] = safe_float(row.get("PriceBookRatio"))

    # 整理輸出輕量總表
    sorted_list = sorted(stocks.values(), key=lambda x: x["code"])
    output = {
        "updated_at": now_str,
        "source": "TWSE & TPEx Official OpenAPI (公開資料，非即時行情)",
        "total_count": len(sorted_list),
        "stocks": sorted_list,
    }

    index_path = os.path.join(DATA_DIR, "stocks_index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))

    print(f"更新完成！共寫入 {len(sorted_list)} 檔上市櫃股票至 {index_path}")

if __name__ == "__main__":
    main()
