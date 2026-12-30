import base64
import json
import os
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
from med_search import search_official_side_effects, build_med_search_task
from rag_helper import load_chunks, embed_texts
from agent import run_agent

# 載入環境變數 (支援本機 .env 與 Streamlit Cloud Secrets)
load_dotenv()

def read_setting(name, default=""):
    try:
        val = st.secrets.get(name)
    except Exception:
        val = None
    return str(val if val is not None else os.getenv(name, default)).strip()

st.set_page_config(page_title="智慧藥袋翻譯與用藥小幫手", page_icon="💊", layout="centered")

st.title("💊 智慧藥袋翻譯與用藥小幫手")
st.caption("上傳藥袋照片 → 辨識藥物資訊 → 呼叫官方衛教搜尋與來源查核")

# 醫療安全免責聲明
st.warning("⚠️ **免責聲明**：本系統僅供資訊整理與衛教參考，不能取代醫師或藥師之專業診斷。若服藥後出現嚴重不適，請立即就醫。")

# === 符合第 13 週教學風格：API 開關（預設關閉，0 次 API） ===
enable_api = st.checkbox("啟用真實 API（勾選後，點擊判讀或官方查詢才會呼叫 OpenAI 並可能產生費用）", value=False)

# 初始化暫存狀態
st.session_state.setdefault("med_result", None)
st.session_state.setdefault("web_search_cache", {})
st.session_state.setdefault("offline_task", None)
st.session_state.setdefault("offline_error", "")
st.session_state.setdefault("agent_result", None)
st.session_state.setdefault("session_requests", 0)
st.session_state.setdefault("rag_vectors_cache", None)

# 切換模式或按清除時重置狀態
if st.session_state.get("last_mode") != enable_api:
    st.session_state.med_result = None
    st.session_state.web_search_cache = {}
    st.session_state.last_mode = enable_api

if st.button("清除結果"):
    st.session_state.med_result = None
    st.session_state.web_search_cache = {}
    st.session_state.offline_task = None
    st.session_state.offline_error = ""

# === 離線模擬資料（0 次 API，供未啟用 API 時測試與 Demo 保險） ===
DEMO_MED_RESULT = {
    "medications": [
        {
            "drug_name": "Acetaminophen (乙醯胺酚)",
            "purpose": "退燒、緩解輕度至中度疼痛（如頭痛、牙痛、經痛、肌肉痠痛）。",
            "usage": "成人每次 1 錠，視需要每 4～6 小時服用一次，每日最高不超過 4,000 毫克（一般為 8 錠）。",
            "side_effects": "正常劑量下罕見副作用；偶有噁心、輕微腸胃不適或皮膚紅疹。",
            "precautions": "服藥期間應避免飲酒；請勿同時服用其他含乙醯胺酚成分的感冒藥，以免過量傷肝。"
        }
    ]
}

DEMO_WEB_RESULT = {
    "answer": (
        "【離線模擬查詢結果】\n"
        "- **常見副作用**：一般治療劑量下副作用少見，但若出現皮膚紅疹、搔癢、發黃（黃疸）或尿液顏色變深等異常症狀，應立即停藥就醫。\n"
        "- **用藥禁忌與注意事項**：嚴重肝腎功能不全者應諮詢醫師或藥師；切勿與酒精併服，以免增加肝臟損傷風險。"
    ),
    "citations": [
        {"title": "衛生福利部食品藥物管理署（藥品安全資訊）", "url": "https://www.fda.gov.tw/"},
        {"title": "衛生福利部（用藥安全宣導）", "url": "https://www.mohw.gov.tw/"}
    ],
    "search_queries": ["Acetaminophen (乙醯胺酚) 副作用 禁忌 注意事項"]
}

# 定義結構化輸出 JSON Schema
MEDICATION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "medication_bag_info",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "medications": {
                    "type": "array",
                    "description": "藥袋中辨識出的所有藥品清單",
                    "items": {
                        "type": "object",
                        "properties": {
                            "drug_name": {"type": "string", "description": "藥物商品名或學名（若無法辨識請填「未提及」）"},
                            "purpose": {"type": "string", "description": "白話文說明此藥的主要用途與適應症"},
                            "usage": {"type": "string", "description": "服用劑量與時間（例如：飯後服用、每日三次每次一顆）"},
                            "side_effects": {"type": "string", "description": "藥袋上標示的副作用；沒印就填「藥袋未標示」"},
                            "precautions": {"type": "string", "description": "飲食禁忌或特別注意事項（如避免開車、勿配葡萄柚）"}
                        },
                        "required": ["drug_name", "purpose", "usage", "side_effects", "precautions"],
                        "additionalProperties": False
                    }
                }
            },
            "required": ["medications"],
            "additionalProperties": False
        }
    }
}

def encode_image(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode("utf-8")

# ==========================================================
# 區塊一：離線練習區（同畫面保留，0 次 API 測試 Skill-like 模組）
# ==========================================================
st.subheader("1️⃣ 離線：測試搜尋規格模組（0 次 API）")
with st.form("offline_form"):
    st.caption("自己扮演模型輸入藥名，驗證 build_med_search_task 的輸入檢查與官方網域限制：")
    manual_drug = st.text_input("藥品名稱", value="Acetaminophen")
    manual_scope = st.selectbox("scope", ["用藥安全", "不在範圍"])
    offline_submitted = st.form_submit_button("檢查搜尋規格")

if offline_submitted:
    st.session_state.offline_task = None
    st.session_state.offline_error = ""
    try:
        st.session_state.offline_task = build_med_search_task(manual_drug, manual_scope)
    except Exception as e:
        st.session_state.offline_error = str(e)

if st.session_state.offline_error:
    st.error(f"模組檢查攔截：{st.session_state.offline_error}")
if st.session_state.offline_task is not None:
    st.info("檢查通過！以下是 Skill-like 模組產生的官方搜尋規格（0 次 API，未連線搜尋）：")
    st.json(st.session_state.offline_task)

st.divider()

# ==========================================================
# 區塊二：藥袋上傳與判讀區（依 API 開關決定走模擬或真實呼叫）
# ==========================================================
st.subheader("2️⃣ 藥袋照片辨識與官方副作用查詢")
uploaded_file = st.file_uploader("📸 請上傳或拍攝藥袋照片 (JPG / PNG)", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    st.image(uploaded_file, caption="已上傳的藥袋照片", use_container_width=True)

if st.button("🔍 開始判讀藥袋資訊", type="primary", use_container_width=True):
    st.session_state.web_search_cache = {}
    if not enable_api:
        # 離線模式：載入範例藥袋結果
        st.session_state.med_result = DEMO_MED_RESULT
        st.info("目前未啟用真實 API，已載入範例藥袋辨識結果（0 次 API）。")
    else:
        api_key = read_setting("OPENAI_API_KEY")
        if not api_key:
            st.error("找不到 OPENAI_API_KEY，請檢查 .env 或 Streamlit Cloud Secrets 設定。")
        elif uploaded_file is None:
            st.warning("請先上傳一張藥袋照片再進行判讀。")
        else:
            with st.spinner("AI 藥師正在仔細判讀藥袋文字與成分..."):
                try:
                    client = OpenAI(api_key=api_key)
                    base64_image = encode_image(uploaded_file)
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "你是一位專業且親切的臨床藥師。請仔細閱讀使用者上傳的藥袋照片，"
                                    "萃取出每一項藥物的名稱、用途、服用方式、副作用與注意事項。"
                                    "請用長輩也看得懂的白話繁體中文說明。只能根據藥袋上印出的內容，不可用藥名或醫學常識推測；沒印的欄位請填「藥袋未標示」。"
                                    "若圖片模糊完全無法辨識某欄位，請填「無法辨識，請洽詢藥師」，切勿隨意猜測。"
                                )
                            },
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": "請幫我判讀這張藥袋上的所有藥物資訊："},
                                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                                ]
                            }
                        ],
                        response_format=MEDICATION_SCHEMA,
                        temperature=0.2
                    )
                    st.session_state.med_result = json.loads(response.choices[0].message.content)
                except Exception as e:
                    st.error(f"判讀過程中發生錯誤：{e}")

# === 顯示藥品卡片與官方查詢按鈕 ===
if st.session_state.med_result is not None:
    result = st.session_state.med_result
    meds = result.get("medications", [])

    if not meds:
        st.info("未在圖片中偵測到明確的藥物資訊，請確認照片是否清晰。")
    else:
        st.success(f"共辨識出 {len(meds)} 項藥物資訊！")
        for idx, med in enumerate(meds, 1):
            with st.container(border=True):
                st.subheader(f"💊 藥物 {idx}：{med['drug_name']}")
                st.markdown(f"**🎯 主要用途**：{med['purpose']}")
                st.markdown(f"**⏰ 服用方式**：{med['usage']}")
                st.markdown(f"**⚠️ 常見副作用**：{med['side_effects']}")
                st.markdown(f"**🚫 注意事項**：{med['precautions']}")

                if st.button(f"🌐 查詢「{med['drug_name']}」官方副作用與來源", key=f"search_{idx}"):
                    if not enable_api:
                        try:
                            task = build_med_search_task(med["drug_name"])
                            st.session_state.web_search_cache[idx] = {
                                "ok": True,
                                "data": DEMO_WEB_RESULT,
                                "task": task
                            }
                        except Exception as e:
                            st.session_state.web_search_cache[idx] = {"ok": False, "error": str(e)}
                    else:
                        api_key = read_setting("OPENAI_API_KEY")
                        if not api_key:
                            st.session_state.web_search_cache[idx] = {"ok": False, "error": "找不到 OPENAI_API_KEY"}
                        else:
                            with st.spinner("正在檢索衛福部/食藥署官方資料..."):
                                try:
                                    web_info = search_official_side_effects(api_key, med["drug_name"])
                                    st.session_state.web_search_cache[idx] = {"ok": True, "data": web_info}
                                except Exception as e:
                                    st.session_state.web_search_cache[idx] = {"ok": False, "error": str(e)}

                # 顯示查詢結果
                search = st.session_state.web_search_cache.get(idx)
                if search:
                    if search["ok"]:
                        st.markdown(search["data"]["answer"])
                        for c in search["data"]["citations"]:
                            st.markdown(f"- [{c['title']}]({c['url']})")
                    else:
                        st.error(f"查詢失敗：{search['error']}")

st.divider()

# ==========================================================
# 區塊三：雙工具 Agent 用藥問答（RAG 本地衛教 ＋ 官方網站搜尋）
# ==========================================================
SESSION_MAX_REQUESTS = 30
st.subheader("3️⃣ 雙工具 Agent 用藥問答")
st.caption(f"本 session 已送出 API 請求：{st.session_state.session_requests} / {SESSION_MAX_REQUESTS}")

# 讀取本地衛教文件資訊（符合 SPEC 畫面第 1 點）
rag_chunks = load_chunks("data")
file_counts = {}
for c in rag_chunks:
    file_counts[c["source"]] = file_counts.get(c["source"], 0) + 1
if file_counts:
    info_text = "、".join([f"`{k}`（{v} 段）" for k, v in file_counts.items()])
    st.caption(f"📚 已收錄本地衛教文件：{info_text}")
else:
    st.warning("目前 `data/` 資料夾內沒有找到 `.txt` 衛教文件。")

agent_question = st.text_input(
    "請輸入用藥疑問（例如：忘記吃藥怎麼辦？／這個藥可以配葡萄柚汁嗎？官方有什麼警語？）",
    value="",
    key="agent_question_input"
)

if st.button("🤖 送出問題給 Agent", use_container_width=True):
    st.session_state.agent_result = None
    q = agent_question.strip()

    if not q:
        st.warning("請先輸入用藥疑問再送出。")
    elif not enable_api:
        # 離線模式：不消耗 API，直接回傳範例紀錄
        st.session_state.agent_result = {
            "question": q,
            "status": "answered",
            "answer": "【離線模擬回答】目前未啟用真實 API，無法實際呼叫模型與搜尋工具。請勾選上方「啟用真實 API」後再進行測試。\n\n本系統僅供衛教參考，實際用藥請遵照醫師與藥師指示。",
            "source_ids": [],
            "official_urls": [],
            "sources": {},
            "steps": [
                {
                    "輪次": 1,
                    "工具": "離線模式",
                    "參數": json.dumps({"question": q}, ensure_ascii=False),
                    "是否執行": "否（離線）",
                    "結果摘要": "0 次 API 模擬預覽",
                    "RAG代號": "-",
                    "官方網址數": "-",
                }
            ],
            "end_reason": "離線模擬模式（0 次 API）",
            "api_requests": 0,
        }
    else:
        api_key = read_setting("OPENAI_API_KEY")
        if not api_key:
            st.error("找不到 OPENAI_API_KEY，請檢查 .env 或 Streamlit Cloud Secrets 設定。")
        elif st.session_state.session_requests >= SESSION_MAX_REQUESTS:
            st.error(f"已達本 session 請求上限（{SESSION_MAX_REQUESTS} 次），已擋下請求以控制成本。")
        else:
            with st.spinner("Agent 正在思考並調度本地衛教與官方搜尋工具..."):
                try:
                    embed_model = read_setting("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
                    chat_model = read_setting("OPENAI_MODEL", "gpt-4o-mini")

                    # 快取本地衛教文件向量，同一個 session 不重複計算 Embedding
                    if rag_chunks and st.session_state.rag_vectors_cache is None:
                        client = OpenAI(api_key=api_key, max_retries=0, timeout=60.0)
                        st.session_state.rag_vectors_cache = embed_texts(
                            client, embed_model, [c["text"] for c in rag_chunks]
                        )
                        st.session_state.session_requests += 1

                    vectors = st.session_state.rag_vectors_cache or []
                    res = run_agent(
                        api_key=api_key,
                        question=q,
                        chunks=rag_chunks,
                        vectors=vectors,
                        model=chat_model,
                        embed_model=embed_model,
                    )
                    st.session_state.session_requests += res.get("api_requests", 0)
                    st.session_state.agent_result = res
                except Exception as e:
                    st.error(f"Agent 執行失敗：{e}")

# 顯示 Agent 回答、來源原文與 7 欄位執行紀錄表格
agent_res = st.session_state.agent_result
if agent_res is not None:
    st.markdown(f"**狀態**：`{agent_res['status']}`｜**結束原因**：{agent_res['end_reason']}")
    st.markdown(agent_res["answer"].replace("\\n", "\n"))

    # 符合 SPEC 規定：只有 answered 才列出引用段落與官方網址
    if agent_res["status"] == "answered":
        if agent_res["source_ids"]:
            st.markdown("**📄 引用的本地衛教原文段落：**")
            for sid in agent_res["source_ids"]:
                src = agent_res["sources"].get(sid)
                if src:
                    with st.expander(f"[{sid}] {src['source']}"):
                        st.write(src["text"])

        if agent_res["official_urls"]:
            st.markdown("**🌐 引用的台灣官方來源：**")
            for url in agent_res["official_urls"]:
                st.markdown(f"- [{url}]({url})")

    # 7 欄位執行步驟表格
    if agent_res["steps"]:
        st.markdown("**🧭 Agent 每一步執行紀錄：**")
        st.dataframe(agent_res["steps"], use_container_width=True, hide_index=True)

    # 下載本題紀錄（JSON，不含金鑰）
    st.download_button(
        label="⬇️ 下載本題紀錄 (JSON)",
        data=json.dumps(agent_res, ensure_ascii=False, indent=2),
        file_name="agent_record.json",
        mime="application/json",
    )