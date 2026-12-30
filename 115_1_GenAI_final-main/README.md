# 💊 智慧藥袋翻譯與用藥小幫手

結合 **Vision 藥袋辨識**、**本地衛教 RAG 檢索**、**台灣官方網站搜尋** 與 **雙工具 Agent 決策迴圈** 的 Streamlit 應用程式。

> ⚠️ **免責聲明**：本系統僅供資訊整理與衛教參考，不能取代醫師或藥師之專業診斷。若服藥後出現嚴重不適，請立即就醫。
我們有設官方網域白名單（只允許 fda.gov.tw、mohw.gov.tw、nhi.gov.tw），但實測發現部分政府子網域（如 sp1.hso.mohw.gov.tw 的舊問答頁）會因網站改版或搜尋引擎快取殘留而出現 404 Not Found。這也是為什麼我們必須保留引用連結讓使用者能親自點開核對，而不是盲信 AI。

---

## 🌐 線上展示與驗收

- **Streamlit Cloud 雲端網址**：[https://docznmwm7zh3fhdjpnxazd.streamlit.app/](https://docznmwm7zh3fhdjpnxazd.streamlit.app/)
- **GitHub Repo**：[https://github.com/a113223001-cyber/115_1_GenAI-App-Development/tree/main/115_1_GenAI_final-main](https://github.com/a113223001-cyber/115_1_GenAI-App-Development/tree/main/115_1_GenAI_final-main)
- **系統規格**：[SPEC.md](SPEC.md)
- **期末驗收表**：[期末驗收表.md](期末驗收表.md)
- **AI 使用紀錄**：[AI使用紀錄.md](AI使用紀錄.md)

雲端版本不需要登入即可開啟。未勾選「啟用真實 API」時可使用離線模擬功能；勾選後才會呼叫 OpenAI API。

---

## 🧪 驗收畫面與紀錄

| 情境 | 測試問題／操作 | 結果紀錄 | 畫面截圖 |
|---|---|---|---|
| 無關問題攔截 | 「明天台北會下雨嗎？」 | [agent_record (1).json](records/agent_record%20(1).json) | [rec1.png](pic/rec1.png) |
| 僅官方搜尋 | 「Acetaminophen 有什麼副作用與警語？」 | [agent_record (3).json](records/agent_record%20(3).json) | [rec3.png](pic/rec3.png) |
| 雙工具整合 | 「忘記吃藥怎麼辦？另外 Acetaminophen 官方有什麼禁忌？」 | [agent_record (4).json](records/agent_record%20(4).json) | [rec4.png](pic/rec4.png) |
| 保力達 B 官方搜尋 | 「保力達 B是飲料嗎？」 | [agent_record (7).json](records/agent_record%20(7).json) | [rec7.png](pic/rec7.png) |

驗收測試的 JSON 檔案包含問題、狀態、回答、來源、工具執行步驟與 API 呼叫數，不包含 OpenAI API Key。

### 藥袋照片辨識測試圖

![藥袋照片範例](pic/med1.jpg)

此圖可作為 Vision 功能測試的上傳範例。畫面截圖展示了無關問題攔截、官方搜尋、雙工具整合與保力達 B 查詢等實際操作結果。

### 驗收畫面摘要

#### 無關問題攔截

![無關問題驗收](pic/rec1.png)

#### 官方網站搜尋

![Acetaminophen 官方搜尋驗收](pic/rec3.png)

#### 雙工具 Agent 整合

![雙工具 Agent 驗收](pic/rec4.png)

#### 保力達 B 官方搜尋

![保力達 B 官方搜尋驗收](pic/rec7.png)

完整驗收判定請參閱[期末驗收表.md](期末驗收表.md)。

---

## ✨ 功能特色

1. **離線搜尋規格測試（0 次 API）**：在不消耗額度的情況下，測試 `med_search.py` 的參數檢查與官方網域限制。
2. **藥袋照片辨識（Vision + Structured Outputs）**：上傳藥袋照片，自動萃取藥名、用途、服用方式、副作用與注意事項，並提供一鍵查詢台灣官方副作用。
3. **雙工具 Agent 用藥問答**：
   * 自動調度 **本地衛教 RAG**（`data/guide.txt`）與 **台灣官方搜尋**（`fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw`）。
   * 內建防呆守門員（輪數上限、次數上限、重複動作攔截、引用來源核對）。
   * 完整呈現 7 欄位執行紀錄表格，並支援一鍵下載本題 `JSON` 紀錄。
4. **成本控制**：預設關閉真實 API（離線模擬模式），並限制單一 session 最多 `30` 次 API 請求，本地衛教向量支援快取不重複計算。

---

## 📁 專案結構

```text
.
├── app.py              # Streamlit 主程式（UI、藥袋辨識、API 開關與成本控制）
├── agent.py            # 雙工具 Agent 迴圈、防呆守門員、答案驗證與步驟紀錄
├── rag_helper.py       # 本地衛教文件讀取、切段、向量相似度檢索工具
├── med_search.py       # 台灣官方網站搜尋工具與參數檢查
├── SPEC.md             # 系統規格書與驗收標準
├── README.md           # 專案說明文件
├── 期末驗收表.md       # 雲端與實際功能驗收紀錄
├── AI使用紀錄.md       # 開發過程中的 AI 使用與修改紀錄
├── data/
│   └── guide.txt       # 本地通用用藥衛教文件（以空白行分段）
├── pic/
│   ├── med1.jpg        # 藥袋照片辨識測試圖片
│   ├── rec1.png        # 無關問題攔截畫面
│   ├── rec3.png        # 官方搜尋畫面
│   ├── rec4.png        # 雙工具 Agent 畫面
│   └── rec7.png        # 保力達 B 官方搜尋畫面
└── records/            # 驗收測試下載的 JSON 紀錄檔
```

---

## ☁️ 雲端部署方式

本專案部署於 Streamlit Community Cloud。部署時需在應用程式的 **Settings → Secrets** 加入：

```toml
OPENAI_API_KEY = "你的 OpenAI API Key"
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
```

- 金鑰只放於 Streamlit Secrets，不可寫入程式碼或提交至 GitHub。
- 本專案已設定 `.gitignore` 排除 `.env` 與 `.streamlit/secrets.toml`。
- 部署分支與主程式應指向 Repo 根目錄的 `app.py`。
- 雲端公開網址：[https://docznmwm7zh3fhdjpnxazd.streamlit.app/](https://docznmwm7zh3fhdjpnxazd.streamlit.app/)

---

## 🚀 本機啟動方式

### 1. 安裝套件
```bash
pip install streamlit openai python-dotenv
```

### 2. 設定環境變數
在專案根目錄建立 `.env` 檔案（請勿將 `.env` 上傳至 GitHub）：
```env
OPENAI_API_KEY=你的_OpenAI_API_Key
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

### 3. 啟動應用程式
```bash
python -m streamlit run app.py
```

打開瀏覽器（預設 `http://localhost:8501`）：
* **未勾選**「啟用真實 API」：離線模擬模式（0 次 API），可測試畫面與防呆流程。
* **勾選**「啟用真實 API」：啟用真實 Vision 辨識、RAG 向量檢索、官方網站搜尋與雙工具 Agent。

---

## 🛠️ 技術棧

* **介面**：Streamlit
* **AI 模型**：OpenAI API（`gpt-4o-mini` / `text-embedding-3-small`）
* **架構**：Agent（Function Calling + Structured Outputs）+ RAG + Vision + Web Search

---

## 🔒 限制與成本估算

- 預設為離線模式，介面與搜尋規格測試不會消耗 API 額度。
- 單一 Streamlit session 最多送出 `30` 次 API請求。
- Agent 每題最多 `4` 輪；`search_local_guide` 與 `search_official_side_effects` 各最多呼叫 `2` 次。
- 本地衛教向量會在同一 session 快取，不重複計算相同文件向量。
- 使用真實 API 時會消耗 OpenAI 模型、Embedding 與官方網站搜尋費用；實際成本依模型用量與查詢輪數變動。
- 本地衛教資料僅限 `data/guide.txt`；若內容不足，系統會回傳 `insufficient` 而不是自行編造醫療建議。