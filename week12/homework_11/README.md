# 第 11 回家作業：一張自己的圖

## 任務與素材

- 任務：圖片問答；正常題詢問海報日期與報名代碼，資訊不足題詢問海報未提供的報名費。
- 原圖：[homework_poster.png](homework_poster.png)，自行製作的虛構讀書會海報，沒有個資。
- 使用同一個課堂 Vision App：[student/app.py](../week12_vision_revised/student/app.py)。A 的 `build_image_content` 已完成；不另建 App。
- 學生 Notebook：[學生Notebook.ipynb](學生Notebook.ipynb)，包含 A 自我檢查、課堂 B 紀錄、兩筆作業紀錄回查與反思欄。

## 版本與啟動

- Python：3.14
- Streamlit：1.63.0
- OpenAI Python SDK：2.49.0
- Pillow：12.3.0
- 啟動方式：在 Repo 根目錄執行

```powershell
python -m streamlit run week12/week12_vision_revised/student/app.py
```

使用真實 API 前，依課堂 README 設定本機 `.env` 的 `OPENAI_API_KEY`；不可把金鑰貼入 Notebook、紀錄或提交 Git。

## 請求次數與未測限制

- 教師示範：課程要求 8 次；這是課堂示範次數，不是本次作業請求。
- 本次作業學生 API：0 次；目前沒有 API key，也沒有教師實測紀錄可供這張新海報引用。
- 正常題與資訊不足題：各預定 1 次，共 2 次，但尚未執行。`homework_normal_untested.json` 與 `homework_insufficient_untested.json` 是**未測追蹤紀錄，不是 App 下載檔或模型輸出**；模型欄依規定標示「未測」。
- detail 選做：0 次；沒有額外重跑。
- 因尚未送出請求，模型是否能讀出海報日期、代碼，以及能否拒答海報未提供的費用，目前都未測。請設定金鑰後在同一個 App 各送出一次、下載真實紀錄，再依 Notebook 的 10-1 回查；以真實結果取代未測追蹤紀錄。
- 日期／數字及其位置可先人工回看原圖：`2026年12月20日` 位於海報中央偏上的「活動日期」區塊；`3816` 位於左下「報名代碼」區塊。這是人工觀察，不是模型測試結果。
- 邊界預期：海報沒有報名費，預期回答「無法從圖片確認」；若模型補出金額，應記為補造，修改問題以明確要求只依圖作答，再用新請求重測。尚未重測，不能沿用任何舊答案。

課堂 9-1 表格中的其他圖片結果依使用者提供的文字保留在 Notebook，與本次海報作業分開；未取得那些項目的原始下載紀錄，故不把它們當作本次圖片的證據或重測結果。
