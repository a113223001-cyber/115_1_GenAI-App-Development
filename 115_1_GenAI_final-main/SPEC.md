# 智慧藥袋翻譯與用藥小幫手 — 系統規格書（SPEC.md）

- **雲端 App**：https://docznmwm7zh3fhdjpnxazd.streamlit.app/
- **GitHub Repo**：https://github.com/a113223001-cyber/115_1_GenAI-App-Development/tree/main/115_1_GenAI_final-main
- **驗收版本日期**：2026-12-27

## 1. 專案目標與架構

本系統結合 **Vision（藥袋照片辨識）**、**RAG（本地衛教手冊檢索）**、**Official Web Search（台灣官方網站搜尋）** 與 **Agent（雙工具決策迴圈）**，協助使用者翻譯藥袋資訊，並在有明確來源依據的前提下回答用藥衛教與副作用問題。

### 4 模組系統架構
* **`app.py`**：Streamlit 前端介面、API 開關（預設離線 0 次 API）、離線模擬資料、藥袋照片辨識（Vision + Structured Outputs）、session 請求上限控制、RAG 向量快取與 JSON 紀錄下載。
* **`med_search.py`**：台灣官方網站搜尋工具與防呆規格檢查模組（`build_med_search_task`、`search_official_side_effects`），限定網域為 `fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw`。
* **`rag_helper.py`**：本地衛教 RAG 檢索工具（`load_chunks`、`split_chunks`、`cosine_similarity`、`rank_chunks`、`embed_texts`、`search_local_guide`）。
* **`agent.py`**：雙工具決策大腦，負責最多 4 輪的 Agent 迴圈、防呆守門員（工具上限、重複動作攔截、參數驗證）、最終答案 JSON Schema 驗證與 7 欄位執行步驟紀錄。

---

## 2. 核心規格與輸出格式

### 2-1 最終回答 Structured Outputs（JSON Schema）
`agent.py` 強制要求模型在最後一輪輸出以下固定結構，並由 `_validate_final_answer()` 進行二次核對：

```json
{
  "status": "answered | insufficient",
  "answer": "回答內容（若 answered，末尾須包含衛教免責提醒）",
  "source_ids": ["r1", "r2"],
  "official_urls": ["https://www.fda.gov.tw/..."]
}
```

* **`status="answered"`**：必須至少包含一個本題**實際查到**的 `source_ids`（`r1, r2...`）或合法的 `official_urls`；否則系統會自動降級為 `insufficient`。
* **`status="insufficient"`**：無關問題（如天氣、股票）或查無足夠證據時使用，禁止編造醫療建議。

### 2-2 執行步驟紀錄（7 欄位）
每次工具呼叫（含被防呆攔截的呼叫）都會記錄以下 7 欄位，顯示於前端表格並可下載為 JSON：
`輪次`、`工具`、`參數`、`是否執行`、`結果摘要`、`RAG代號`、`官方網址數`。

### 2-3 藥袋照片辨識介面

* 輸入：JPG／JPEG／PNG藥袋照片，以及是否啟用真實 API。
* 未啟用 API：載入離線模擬藥品資料，API 請求數保持為 0。
* 啟用 API：透過 OpenAI Vision 擷取藥品名稱、用途、服用方式、副作用與注意事項；模型回應須符合 `medication_bag_info` JSON Schema。
* 畫面：顯示已上傳圖片、藥物卡片與「查詢官方副作用與來源」按鈕。
* 若圖片模糊或無法辨識欄位，不可自行猜測；模型應填「無法辨識，請洽詢藥師」或對應安全提示。

---

## 3. 防呆與成本控制機制

| 項目 | 規則與上限 | 實作位置 |
| :--- | :--- | :--- |
| **預設離線模式** | API 開關預設關閉（0 次 API），提供模擬資料供介面測試 | `app.py` |
| **Session 請求上限** | 單一 session 最多 `30` 次 API 請求，超過即擋下 | `app.py` |
| **Agent 思考輪數上限** | 每題最多 `4` 輪（最後一輪僅輸出結構化答案，不再開放工具） | `agent.py` |
| **單工具呼叫上限** | `search_local_guide` 最多 2 次；`search_official_side_effects` 最多 2 次 | `agent.py` |
| **重複動作攔截** | 若模型提出與先前完全相同的工具名稱與參數，直接攔截不執行 | `agent.py` |
| **RAG 參數與門檻** | `query` 長度 1～50 字；`top_k=3`、`min_score=0.2`；整題共用代號 `r1, r2...` | `rag_helper.py` |
| **官方搜尋白名單** | `scope` 必須為「用藥安全」；網址僅保留 `fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw` | `med_search.py` / `agent.py` |
| **向量快取** | 同一個 session 內相同本地衛教內容僅計算一次 Embedding；切換模式不應重複計算既有快取 | `app.py` |
| **金鑰處理** | 金鑰僅讀取本機 `.env` 或 Streamlit Cloud Secrets，不得寫入程式碼、紀錄檔或 GitHub | `app.py` |

---

## 4. 本地衛教資料來源（`data/guide.txt`）

* **檔案路徑**：`data/guide.txt`（以空白行 `\n\n` 分段，共 13 段）
* **內容主題**：台灣官方宣導之用藥安全常識（含止痛藥與感冒藥五不原則：不過量、不併用、不長期、不刺激、不亂買等）。
* **參考來源**（請依實際貼入之網頁補齊）：
  * 衛生福利部食品藥物管理署（`https://www.fda.gov.tw/`）— 止痛藥與感冒藥五不原則等宣導文章
  * 衛生福利部（`https://www.mohw.gov.tw/`）— 用藥安全相關衛教資料

---

## 5. 驗收測試情境（紀錄存放於 `records/`）

| 編號 | 測試情境 | 測試問題 | 預期工具呼叫 | 預期狀態 | 紀錄檔 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | 僅官方搜尋／保力達 B | 保力達 B是飲料嗎？ | `search_official_side_effects` | `answered` | `records/agent_record (7).json` |
| 2 | 僅官方搜尋／Acetaminophen | Acetaminophen 有什麼副作用與警語？ | `search_official_side_effects` | `answered` | `records/agent_record (3).json` |
| 3 | 雙工具整合 | 忘記吃藥怎麼辦？另外 Acetaminophen 官方有什麼禁忌？ | RAG 與官方搜尋皆呼叫 | `answered` | `records/agent_record (4).json` |
| 4 | 無關問題攔截 | 明天台北會下雨嗎？ | 無（0 次工具呼叫） | `insufficient` | `records/agent_record (1).json` |

驗收結果以 [期末驗收表.md](期末驗收表.md)為正式判定；畫面截圖與完整紀錄索引以 [README.md](README.md)為準。

---

## 6. 部署與使用規格

* 雲端平台：Streamlit Community Cloud。
* 雲端網址：https://docznmwm7zh3fhdjpnxazd.streamlit.app/
* Secrets 必須包含 `OPENAI_API_KEY`；選用設定 `OPENAI_MODEL` 與 `OPENAI_EMBEDDING_MODEL`。
* 預設執行入口為專案根目錄的 `app.py`。
* 公開頁面應可在未登入情況下開啟，並預設使用離線模擬模式以降低風險與成本。
* `README.md` 需說明功能、架構、使用方式、限制、成本估算與雲端網址。

---

## 7. 變更紀錄

| 日期 | 修改內容 | 修改原因 |
| :--- | :--- | :--- |
| 2026-12-27 | 第 1 題驗收情境改為「保力達 B是飲料嗎？」，紀錄改用 `agent_record (7).json` | 原檔案已更新為保力達 B 官方搜尋情境 |
| 2026-12-27 | 補充雲端網址、GitHub Repo、Vision 介面、金鑰處理與部署規格 | 確認 README、雲端部署及實際程式介面後同步規格 |