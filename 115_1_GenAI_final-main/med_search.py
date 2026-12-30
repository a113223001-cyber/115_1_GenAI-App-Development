from urllib.parse import urlsplit
from openai import OpenAI

# 台灣官方醫藥與衛教網域（不加 https://）
OFFICIAL_MED_DOMAINS = [
    "fda.gov.tw",   # 衛生福利部食品藥物管理署
    "mohw.gov.tw",  # 衛生福利部
    "nhi.gov.tw",   # 中央健康保險署
]

def build_med_search_task(drug_name: str, scope: str = "用藥安全"):
    """Skill-like 模組：檢查藥名並組裝官方搜尋規格（0 次 API）。"""
    if scope != "用藥安全":
        raise ValueError("本工具僅限查詢用藥安全與副作用官方資訊。")
    if not isinstance(drug_name, str):
        raise ValueError("藥品名稱須為字串。")

    drug_name = drug_name.strip()
    invalid_words = {"", "未提及", "無法辨識", "無法辨識，請洽詢藥師"}
    if drug_name in invalid_words or not (1 <= len(drug_name) <= 80):
        raise ValueError("無法取得有效藥品名稱，停止連網搜尋。")
    if "://" in drug_name or "www." in drug_name or "\n" in drug_name:
        raise ValueError("藥品名稱不可含網址或換行。")

    return {
        "query": f"{drug_name} 副作用 禁忌 注意事項",
        "allowed_domains": list(OFFICIAL_MED_DOMAINS),
    }


def allowed_url(url: str, domains: list[str]) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def page_of(url: str) -> str:
    part = urlsplit(url)
    return (part.hostname or "").lower() + part.path.rstrip("/")


def read_search_result(response, domains: list[str]) -> dict:
    """原封不動沿用課堂提供的搜尋結果檢查函式。"""
    if response.status != "completed":
        raise ValueError("搜尋回答未完成，不保存部分結果")
    searches = [x for x in response.output if x.type == "web_search_call"]
    if not searches or any(x.status != "completed" for x in searches):
        raise ValueError("沒有完成網路搜尋，不把一般回答當作搜尋成果")

    urls, queries = [], []
    for search in searches:
        if search.action.type == "search":
            urls += [s.url for s in (search.action.sources or []) if s.type == "url"]
            queries += search.action.queries or ([search.action.query] if search.action.query else [])
    if not urls or any(not allowed_url(u, domains) for u in urls):
        raise ValueError("缺少查閱來源，或來源超出指定官方網域")

    consulted_pages = {page_of(u) for u in urls}
    citations = []
    for item in response.output:
        if item.type != "message":
            continue
        for content in item.content:
            for note in getattr(content, "annotations", None) or []:
                if note.type != "url_citation":
                    continue
                if not allowed_url(note.url, domains) or page_of(note.url) not in consulted_pages:
                    raise ValueError("引用不在本次查閱來源內")
                citation = {"title": (note.title or "").strip() or note.url, "url": note.url}
                if citation not in citations:
                    citations.append(citation)

    answer = response.output_text.strip()
    if not answer or not citations:
        raise ValueError("沒有可引用的官方答案；請改為人工洽詢藥師。")

    return {
        "answer": answer,
        "citations": citations,
        "consulted_urls": urls,
        "search_queries": queries,
    }


def search_official_side_effects(api_key: str, drug_name: str, model: str = "gpt-5.4-mini") -> dict:
    """整合函式：先過 Skill-like 檢查，再呼叫 Responses API 內建 web_search。"""
    task = build_med_search_task(drug_name)

    with OpenAI(api_key=api_key, max_retries=0, timeout=60.0) as client:
        response = client.responses.create(
            model=model,
            instructions=(
                "你是專業且謹慎的臨床藥師助理。請只根據搜尋到的官方網站內容，"
                "用白話繁體中文整理該藥品的「常見副作用」與「用藥禁忌／注意事項」。"
                "查無資料時請誠實說明，不可編造。"
            ),
            input=f"請查詢：{task['query']}",
            tools=[{"type": "web_search", "filters": {"allowed_domains": task["allowed_domains"]}}],
            tool_choice={"type": "web_search"},
            max_tool_calls=3,
            include=["web_search_call.action.sources"],
            max_output_tokens=3000,
            store=False,
        )

    return read_search_result(response, task["allowed_domains"])