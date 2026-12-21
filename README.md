# TWSE 全市場台股智選雷達（合法安全版）

這是一個可擴充至全市場上市櫃（TWSE + TPEx）台股的靜態前端與自動化公開資料更新架構。

## 檔案結構
- `index.html`：支援搜尋、市場篩選、分頁防卡頓、XSS 防護與 `localStorage` 模擬投組的前端網頁。
- `data/stocks_index.json`：輕量級全市場股票總表（目前附 12 檔種子資料，執行腳本後即為全市場）。
- `scripts/update_all_twse.py`：只使用 TWSE 與 TPEx 官方公開免費 OpenAPI 的更新腳本，無需 API 金鑰、不繞過驗證、含逾時與禮貌間隔。
- `.github/workflows/update_stocks.yml`：GitHub Actions 自動排程設定（台股盤後自動更新）。

## 本機執行方式
1. **啟動網頁**（避免瀏覽器直接開 `file://` 擋住 `fetch` JSON）：
   ```bash
   python -m http.server 8000
   ```
   接著開啟瀏覽器前往 `http://localhost:8000`。

2. **更新為全市場上市＋上櫃資料**：
   ```bash
   python scripts/update_all_twse.py
   ```
   更新完成後重新整理網頁，即可看到完整上市櫃台股清單。

## 合規與免責聲明
本工具僅供教學研究與個人篩選參考，非即時報價，亦不構成投資建議、買賣要約或獲利保證。零經手資金、無代操、無自動下單。
