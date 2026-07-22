"""Google Trends data fetcher using pytrends (free, no API key needed).

Fetches keyword interest over time, related queries, and regional interest
to enrich the Digital Trends report with real search data.
"""

import logging
from typing import Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def _safe_pytrends():
    """Import pytrends lazily to avoid startup errors if not installed."""
    try:
        from pytrends.request import TrendReq
        return TrendReq(hl="pt-BR", tz=180, timeout=(10, 25))
    except ImportError:
        logger.error("pytrends not installed. Run: pip install pytrends")
        return None
    except Exception as e:
        logger.warning(f"Failed to initialize pytrends: {e}")
        return None


def fetch_interest_over_time(keywords: list[str], timeframe: str = "today 3-m") -> dict:
    """Fetch Google Trends interest over time for given keywords.

    Args:
        keywords: List of up to 5 keywords to compare
        timeframe: Timeframe string (e.g., 'today 3-m', 'today 12-m')
    Returns:
        Dict with time series data per keyword
    """
    pt = _safe_pytrends()
    if not pt:
        return {"available": False, "error": "pytrends not available"}

    try:
        # Google Trends accepts max 5 keywords at a time
        kws = keywords[:5]
        pt.build_payload(kws, cat=0, timeframe=timeframe, geo="BR")
        df = pt.interest_over_time()

        if df.empty:
            return {"available": False, "error": "No data returned"}

        # Convert to serializable format
        series = {}
        for kw in kws:
            if kw in df.columns:
                series[kw] = [
                    {"date": idx.strftime("%Y-%m-%d"), "value": int(val)}
                    for idx, val in df[kw].items()
                ]

        # Calculate trends (current vs previous period)
        trends = {}
        for kw, data_points in series.items():
            if len(data_points) >= 4:
                mid = len(data_points) // 2
                first_half = sum(d["value"] for d in data_points[:mid]) / mid
                second_half = sum(d["value"] for d in data_points[mid:]) / (len(data_points) - mid)
                if first_half > 0:
                    change_pct = ((second_half - first_half) / first_half) * 100
                    trends[kw] = {
                        "direction": "up" if change_pct > 5 else ("down" if change_pct < -5 else "stable"),
                        "change_percent": round(change_pct, 1),
                        "avg_interest_current": round(second_half, 1),
                        "avg_interest_previous": round(first_half, 1),
                    }

        return {
            "available": True,
            "timeframe": timeframe,
            "keywords": kws,
            "series": series,
            "trends": trends,
        }

    except Exception as e:
        logger.warning(f"Google Trends interest_over_time failed: {e}")
        return {"available": False, "error": str(e)}


def fetch_related_queries(keywords: list[str]) -> dict:
    """Fetch related and rising queries for each keyword."""
    pt = _safe_pytrends()
    if not pt:
        return {"available": False, "error": "pytrends not available"}

    try:
        kws = keywords[:5]
        pt.build_payload(kws, cat=0, timeframe="today 3-m", geo="BR")
        related = pt.related_queries()

        result = {}
        for kw in kws:
            kw_data = related.get(kw, {})
            top_df = kw_data.get("top")
            rising_df = kw_data.get("rising")

            result[kw] = {
                "top": [],
                "rising": [],
            }

            if top_df is not None and not top_df.empty:
                result[kw]["top"] = [
                    {"query": row["query"], "value": int(row["value"])}
                    for _, row in top_df.head(10).iterrows()
                ]

            if rising_df is not None and not rising_df.empty:
                result[kw]["rising"] = [
                    {"query": row["query"], "value": str(row["value"])}
                    for _, row in rising_df.head(10).iterrows()
                ]

        return {"available": True, "queries": result}

    except Exception as e:
        logger.warning(f"Google Trends related_queries failed: {e}")
        return {"available": False, "error": str(e)}


def fetch_interest_by_region(keywords: list[str]) -> dict:
    """Fetch interest by Brazilian state for the keywords."""
    pt = _safe_pytrends()
    if not pt:
        return {"available": False, "error": "pytrends not available"}

    try:
        kws = keywords[:5]
        pt.build_payload(kws, cat=0, timeframe="today 3-m", geo="BR")
        df = pt.interest_by_region(resolution="REGION", inc_low_vol=True)

        if df.empty:
            return {"available": False, "error": "No regional data"}

        regions = {}
        for kw in kws:
            if kw in df.columns:
                sorted_regions = df[kw].sort_values(ascending=False)
                regions[kw] = [
                    {"region": idx, "interest": int(val)}
                    for idx, val in sorted_regions.head(10).items()
                    if val > 0
                ]

        return {"available": True, "regions": regions}

    except Exception as e:
        logger.warning(f"Google Trends interest_by_region failed: {e}")
        return {"available": False, "error": str(e)}


def fetch_all_trends_data(keywords: list[str]) -> dict:
    """Fetch all Google Trends data for the given keywords."""
    logger.info(f"Fetching Google Trends data for: {keywords}")

    result = {
        "interest_over_time": fetch_interest_over_time(keywords),
        "related_queries": fetch_related_queries(keywords),
        "interest_by_region": fetch_interest_by_region(keywords),
    }

    available_count = sum(1 for v in result.values() if v.get("available"))
    logger.info(f"Google Trends: {available_count}/{len(result)} datasets fetched")

    return result
