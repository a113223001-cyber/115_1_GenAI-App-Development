# 115_1_GenAI-App-Development
## 第 11 週回家作業：整合式 RAG 文件問答系統

### 執行模式與環境版本
* **執行模式**：真實 API 模式（啟用 OpenAI Embedding 與回答生成）
* **向量模型**：`text-embedding-3-small`
* **回答模型**：`GPT-5.4-mini`
* **開發環境**：Python 3.11 / Streamlit / VS Code & Google Colab

### 測試文件與請求次數統計
* **自建測試文件**：`my_note.txt`（2026年校園黑客松活動籌備筆記，共 1 份純文字檔）
* **API 請求次數**：
  * 文件向量化（Embedding）：1 次（建立 `my_note.txt` 向量）
  * 三類問題問答（正常／資訊不足／文件外）：3 次 Embedding 查詢 + 3 次回答生成（共 6 次）
  * 額外邊界重測（調整 `min_score` 門檻）：1 次 Embedding 查詢 + 1 次回答生成（另計 2 次）

### 未測項目
* **多檔案跨文件檢索**：本次僅針對單一自建文字檔（`my_note.txt`）進行測試，尚未測試同時上傳多份 PDF/DOCX 並交叉比對來源的表現。
* **離線關鍵字模式對照**：本次作業重點為真實 API 驗證，未額外產出離線模式的對應紀錄。