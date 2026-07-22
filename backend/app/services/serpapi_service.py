"""SerpApi client — fetches Google SERP data for competitive SEO analysis.

Uses SerpApi (serpapi.com) to get:
- Organic search rankings for competitor domains
- Keyword position tracking
- Ad presence detection
- Featured snippets and SERP features

Requires SERPAPI_API_KEY in environment/settings.
"""

import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

SERPAPI_BASE = "https://serpapi.com/search.json"
TIMEOUT = 20.0


def _fetch_serp(params: dict, api_key: str) -> Optional[dict]:
    """Execute a SerpApi search request."""
    params["api_key"] = api_key
    params["engine"] = params.get("engine", "google")

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.get(SERPAPI_BASE, params=params)
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        logger.warning(f"SerpApi request failed: {e}")
        return None


def search_keyword(keyword: str, api_key: str, gl: str = "br", hl: str = "pt") -> dict:
    """Search a keyword and return organic results + SERP features.

    Args:
        keyword: Search query
        api_key: SerpApi API key
        gl: Country code
        hl: Language code
    Returns:
        Dict with organic results, ads, and SERP features
    """
    if not api_key:
        return {"available": False, "error": "SERPAPI_API_KEY not configured"}

    data = _fetch_serp({
        "q": keyword,
        "gl": gl,
        "hl": hl,
        "num": 20,
    }, api_key)

    if not data:
        return {"available": False, "error": "SerpApi request failed"}

    # Parse organic results
    organic = []
    for r in data.get("organic_results", [])[:20]:
        organic.append({
            "position": r.get("position"),
            "title": r.get("title", ""),
            "link": r.get("link", ""),
            "domain": r.get("displayed_link", "").split("/")[0] if r.get("displayed_link") else "",
            "snippet": r.get("snippet", ""),
        })

    # Parse ads
    ads = []
    for ad in data.get("ads", [])[:5]:
        ads.append({
            "position": ad.get("block_position", "top"),
            "title": ad.get("title", ""),
            "link": ad.get("link", ""),
            "domain": ad.get("displayed_link", "").split("/")[0] if ad.get("displayed_link") else "",
        })

    # SERP features present
    features = []
    if data.get("knowledge_graph"):
        features.append("knowledge_graph")
    if data.get("answer_box"):
        features.append("answer_box")
    if data.get("local_results"):
        features.append("local_pack")
    if data.get("shopping_results"):
        features.append("shopping")
    if data.get("related_questions"):
        features.append("people_also_ask")
    if any(r.get("rich_snippet") for r in data.get("organic_results", [])):
        features.append("rich_snippets")

    # Related searches
    related = [r.get("query", "") for r in data.get("related_searches", [])[:8]]

    return {
        "available": True,
        "keyword": keyword,
        "organic_results": organic,
        "ads": ads,
        "serp_features": features,
        "related_searches": related,
        "total_results": data.get("search_information", {}).get("total_results"),
    }


def fetch_market_news(
    queries: list[str],
    api_key: str,
    gl: str = "br",
    hl: str = "pt",
    max_per_query: int = 6,
    total_cap: int = 18,
) -> dict:
    """Busca notícias REAIS (Google News via SerpApi) para uma lista de queries.

    Usado para aterrar o relatório principal (capítulos de Notícias e
    Movimentos dos Concorrentes) em fatos verificáveis — com fonte, data e URL
    reais — em vez de deixar o LLM inventar.

    Returns:
        {"available": bool, "articles": [{title, source, date, link, snippet, query}], "count": int}
    """
    if not api_key:
        return {"available": False, "error": "SERPAPI_API_KEY not configured", "articles": []}

    articles: list[dict] = []
    seen: set[str] = set()
    for q in queries:
        if not q:
            continue
        data = _fetch_serp({
            "q": q,
            "gl": gl,
            "hl": hl,
            "tbm": "nws",  # Google News
            "num": 20,
        }, api_key)
        if not data:
            continue
        for r in data.get("news_results", [])[:max_per_query]:
            link = r.get("link", "")
            if not link or link in seen:
                continue
            seen.add(link)
            articles.append({
                "title": r.get("title", ""),
                "source": r.get("source", ""),
                "date": r.get("date", ""),
                "link": link,
                "snippet": r.get("snippet", ""),
                "query": q,
            })
            if len(articles) >= total_cap:
                break
        if len(articles) >= total_cap:
            break

    return {"available": bool(articles), "articles": articles, "count": len(articles)}


def track_competitor_positions(
    keywords: list[str],
    competitor_domains: list[str],
    api_key: str,
) -> dict:
    """Track competitor positions across multiple keywords.

    Args:
        keywords: Keywords to search
        competitor_domains: Domains to track (e.g., ['competitor.com.br'])
        api_key: SerpApi API key
    Returns:
        Dict with position matrix per competitor per keyword
    """
    if not api_key:
        return {"available": False, "error": "SERPAPI_API_KEY not configured"}

    # Normalize domains (remove www., trailing slashes)
    clean_domains = []
    for d in competitor_domains:
        d = d.lower().replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
        clean_domains.append(d)

    results = {}
    keywords_searched = 0

    for kw in keywords[:10]:  # Limit to 10 keywords to control API cost
        serp_data = search_keyword(kw, api_key)
        if not serp_data.get("available"):
            continue

        keywords_searched += 1
        kw_positions = {}

        for domain in clean_domains:
            position = None
            for result in serp_data.get("organic_results", []):
                result_domain = result.get("domain", "").lower().replace("www.", "")
                if domain in result_domain or result_domain in domain:
                    position = result.get("position")
                    break

            # Check ads too
            in_ads = False
            for ad in serp_data.get("ads", []):
                ad_domain = ad.get("domain", "").lower().replace("www.", "")
                if domain in ad_domain or ad_domain in domain:
                    in_ads = True
                    break

            kw_positions[domain] = {
                "organic_position": position,
                "in_ads": in_ads,
                "visible": position is not None or in_ads,
            }

        results[kw] = {
            "positions": kw_positions,
            "serp_features": serp_data.get("serp_features", []),
            "total_results": serp_data.get("total_results"),
        }

    # Build competitor summary
    competitor_summary = {}
    for domain in clean_domains:
        positions = []
        visible_count = 0
        ads_count = 0

        for kw, kw_data in results.items():
            pos_data = kw_data.get("positions", {}).get(domain, {})
            if pos_data.get("organic_position"):
                positions.append(pos_data["organic_position"])
            if pos_data.get("visible"):
                visible_count += 1
            if pos_data.get("in_ads"):
                ads_count += 1

        competitor_summary[domain] = {
            "avg_position": round(sum(positions) / len(positions), 1) if positions else None,
            "best_position": min(positions) if positions else None,
            "keywords_ranking": len(positions),
            "keywords_visible": visible_count,
            "keywords_with_ads": ads_count,
            "total_keywords_checked": keywords_searched,
        }

    return {
        "available": True,
        "keywords_searched": keywords_searched,
        "keyword_results": results,
        "competitor_summary": competitor_summary,
    }


def fetch_all_serp_data(
    keywords: list[str],
    competitor_domains: list[str],
    api_key: str,
) -> dict:
    """Fetch all SERP data for the Digital Trends report."""
    logger.info(f"Fetching SerpApi data for {len(keywords)} keywords, {len(competitor_domains)} competitors")

    if not api_key:
        logger.warning("SERPAPI_API_KEY not set — skipping SERP data")
        return {
            "available": False,
            "error": "SERPAPI_API_KEY not configured. Add serpapi_api_key to .env",
            "competitor_tracking": {"available": False},
            "top_keyword_serp": {"available": False},
        }

    # 1. Get detailed SERP for the primary keyword (always)
    top_keyword_serp = search_keyword(keywords[0], api_key) if keywords else {"available": False}

    # 2. Track competitor positions (only if there are domains to track)
    if competitor_domains:
        competitor_tracking = track_competitor_positions(keywords, competitor_domains, api_key)
    else:
        logger.info("No competitor domains to track — fetching organic results for additional keywords")
        # Fetch organic results for up to 3 more keywords (save API credits)
        competitor_tracking = {"available": False, "reason": "no_competitor_domains"}
        additional_serps = {}
        for kw in keywords[1:4]:  # Up to 3 more keywords beyond the top one
            kw_serp = search_keyword(kw, api_key)
            if kw_serp.get("available"):
                additional_serps[kw] = {
                    "organic_top5": [
                        {"position": r["position"], "domain": r["domain"], "title": r["title"]}
                        for r in kw_serp.get("organic_results", [])[:5]
                    ],
                    "has_ads": len(kw_serp.get("ads", [])) > 0,
                    "serp_features": kw_serp.get("serp_features", []),
                }
        if additional_serps:
            competitor_tracking["additional_keyword_serps"] = additional_serps

    return {
        "available": True,
        "competitor_tracking": competitor_tracking,
        "top_keyword_serp": top_keyword_serp,
    }
