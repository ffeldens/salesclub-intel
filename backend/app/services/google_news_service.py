"""Google News via RSS — fonte de notícias GRATUITA (sem API key).

Usa o feed público news.google.com/rss/search para aterrar o relatório
principal em notícias reais (título, fonte, data, link) sem custo. Serve como
padrão gratuito e como fallback da SerpApi. Mesmo shape de retorno de
serpapi_service.fetch_market_news.
"""

import logging
import urllib.parse
import xml.etree.ElementTree as ET
import httpx

logger = logging.getLogger(__name__)

RSS_BASE = "https://news.google.com/rss/search"
TIMEOUT = 20.0


def _fetch_rss(query: str, hl: str, gl: str, ceid: str) -> str | None:
    params = {"q": query, "hl": hl, "gl": gl, "ceid": ceid}
    url = f"{RSS_BASE}?{urllib.parse.urlencode(params)}"
    try:
        with httpx.Client(
            timeout=TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; SalesClubIntel/1.0)"},
        ) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.text
    except Exception as e:
        logger.warning(f"Google News RSS request failed for '{query}': {e}")
        return None


def fetch_market_news_rss(
    queries: list[str],
    max_per_query: int = 6,
    total_cap: int = 18,
    hl: str = "pt-BR",
    gl: str = "BR",
    ceid: str = "BR:pt-419",
) -> dict:
    """Busca notícias reais no Google News (RSS, grátis).

    Returns:
        {"available": bool, "articles": [{title, source, date, link, snippet, query}], "count": int, "source": "google_news_rss"}
    """
    articles: list[dict] = []
    seen: set[str] = set()

    for q in queries:
        if not q:
            continue
        xml_text = _fetch_rss(q, hl, gl, ceid)
        if not xml_text:
            continue
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            logger.warning(f"Google News RSS parse error for '{q}': {e}")
            continue

        added = 0
        for item in root.findall(".//item"):
            link = (item.findtext("link") or "").strip()
            if not link or link in seen:
                continue
            title = (item.findtext("title") or "").strip()
            source_el = item.find("source")
            source = (source_el.text or "").strip() if source_el is not None else ""
            # Google News formata o title como "Título - Fonte" — remove o sufixo.
            if source and title.endswith(f" - {source}"):
                title = title[: -(len(source) + 3)].strip()
            pub_date = (item.findtext("pubDate") or "").strip()

            seen.add(link)
            articles.append({
                "title": title,
                "source": source,
                "date": pub_date,
                "link": link,
                "snippet": "",  # RSS do Google News não traz snippet real
                "query": q,
            })
            added += 1
            if added >= max_per_query or len(articles) >= total_cap:
                break
        if len(articles) >= total_cap:
            break

    return {
        "available": bool(articles),
        "articles": articles,
        "count": len(articles),
        "source": "google_news_rss",
    }
