"""IBGE SIDRA API client — fetches real economic/demographic data for Market Sizing.

Uses free, public APIs:
- IBGE SIDRA: https://apisidra.ibge.gov.br/
- BrasilAPI: https://brasilapi.com.br/
"""

import logging
import httpx
from typing import Optional
from functools import lru_cache

logger = logging.getLogger(__name__)

SIDRA_BASE = "https://apisidra.ibge.gov.br/values"
BRASILAPI_BASE = "https://brasilapi.com.br/api"

# Timeout for external API calls
TIMEOUT = 15.0


async def _fetch_json(url: str) -> Optional[list | dict]:
    """Fetch JSON from URL with error handling."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        logger.warning(f"Failed to fetch {url}: {e}")
        return None


def _fetch_json_sync(url: str) -> Optional[list | dict]:
    """Synchronous version for use in background tasks."""
    try:
        with httpx.Client(
            timeout=TIMEOUT,
            headers={"User-Agent": "Mozilla/5.0 (compatible; SalesClubIntel/1.0)"},
            follow_redirects=True,
        ) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        logger.warning(f"Failed to fetch {url}: {e}")
        return None


def fetch_pib_data() -> dict:
    """Fetch latest GDP data from IBGE SIDRA.
    Table 5932 — PIB trimestral (valores correntes).
    """
    # PIB trimestral - últimos 4 trimestres
    url = f"{SIDRA_BASE}/t/5932/n1/all/v/6561/p/last%204/c11255/90707/d/v6561%201"
    data = _fetch_json_sync(url)
    if not data or len(data) < 2:
        return {"available": False, "error": "PIB data not available"}

    results = []
    for row in data[1:]:  # Skip header
        results.append({
            "period": row.get("D3C", ""),
            "value_brl_millions": row.get("V", ""),
        })

    return {"available": True, "pib_trimestral": results}


def fetch_population_data() -> dict:
    """Fetch population estimate from IBGE.
    Table 6579 — Estimativas de população.
    """
    url = f"{SIDRA_BASE}/t/6579/n1/all/v/9324/p/last%201"
    data = _fetch_json_sync(url)
    if not data or len(data) < 2:
        return {"available": False, "error": "Population data not available"}

    row = data[1]
    return {
        "available": True,
        "population": row.get("V", ""),
        "year": row.get("D2C", ""),
    }


def fetch_sector_data(cnae_code: str = None) -> dict:
    """Fetch sector-level economic data.
    Table 1846 — PIA Empresa (annual industrial survey).
    We use a general approach since specific CNAE lookups can be unreliable.
    """
    # Pesquisa Anual de Comércio — receita bruta por setor
    url = f"{SIDRA_BASE}/t/1379/n1/all/v/706/p/last%201/c12355/allxt"
    data = _fetch_json_sync(url)
    if not data or len(data) < 2:
        return {"available": False, "error": "Sector data not available"}

    sectors = []
    for row in data[1:6]:  # Top 5 sectors
        sectors.append({
            "sector": row.get("D3N", ""),
            "value": row.get("V", ""),
        })

    return {"available": True, "sectors": sectors}


def fetch_cpi_inflation() -> dict:
    """Fetch IPCA (inflation) from IBGE SIDRA.
    Table 1737 — IPCA mensal.
    """
    url = f"{SIDRA_BASE}/t/1737/n1/all/v/2265/p/last%2012"
    data = _fetch_json_sync(url)
    if not data or len(data) < 2:
        return {"available": False, "error": "IPCA data not available"}

    months = []
    for row in data[1:]:
        months.append({
            "period": row.get("D2C", ""),
            "ipca_percent": row.get("V", ""),
        })

    return {"available": True, "ipca_monthly": months}


def fetch_exchange_rate() -> dict:
    """Fetch USD/BRL exchange rate from BrasilAPI (Banco Central)."""
    url = f"{BRASILAPI_BASE}/taxas/v1"
    data = _fetch_json_sync(url)
    if not data:
        return {"available": False, "error": "Exchange rate not available"}

    # Find SELIC and CDI
    result = {}
    for item in data:
        if item.get("nome") == "Selic":
            result["selic"] = item.get("valor")
        elif item.get("nome") == "CDI":
            result["cdi"] = item.get("valor")

    return {"available": True, **result}


def fetch_currency_rates() -> dict:
    """Câmbio ATUAL USD/BRL e EUR/BRL (AwesomeAPI, dados do Banco Central).

    Crítico p/ importadores/distribuidores: é a variável que mais muda e mais
    sustenta recomendações (hedge, precificação, timing de compras). Antes,
    NENHUMA fonte trazia o câmbio real — 'fetch_exchange_rate' devolve Selic/CDI.
    """
    # 1) Fonte primária: AwesomeAPI (Banco Central, tempo real)
    data = _fetch_json_sync("https://economia.awesomeapi.com.br/last/USD-BRL,EUR-BRL")
    if isinstance(data, dict):
        result = {}
        for api_key, out_key in (("USDBRL", "usd_brl"), ("EURBRL", "eur_brl")):
            item = data.get(api_key)
            if item:
                result[out_key] = {
                    "cotacao": item.get("bid"),
                    "variacao_pct": item.get("pctChange"),
                    "data": item.get("create_date"),
                }
        if result:
            return {"available": True, "fonte": "awesomeapi", **result}

    # 2) Fallback grátis: Frankfurter (BCE) — resiliente a 429 da AwesomeAPI
    logger.info("AwesomeAPI indisponível; tentando Frankfurter (BCE) para câmbio...")
    result = {}
    for base, out_key in (("USD", "usd_brl"), ("EUR", "eur_brl")):
        fx = _fetch_json_sync(f"https://api.frankfurter.dev/v1/latest?base={base}&symbols=BRL")
        if isinstance(fx, dict):
            brl = (fx.get("rates") or {}).get("BRL")
            if brl:
                result[out_key] = {"cotacao": brl, "data": fx.get("date")}
    if result:
        return {"available": True, "fonte": "frankfurter", **result}

    return {"available": False, "error": "Currency rates not available"}


def fetch_all_macro_data() -> dict:
    """Fetch all available macroeconomic data for enriching Market Sizing analysis."""
    logger.info("Fetching macroeconomic data from IBGE/BrasilAPI...")

    macro = {
        "cambio": fetch_currency_rates(),  # USD/BRL + EUR/BRL reais (novo)
        "pib": fetch_pib_data(),
        "population": fetch_population_data(),
        "inflation": fetch_cpi_inflation(),
        "rates": fetch_exchange_rate(),  # Selic/CDI (mantido — usado pelo sizing)
    }

    available_count = sum(1 for v in macro.values() if v.get("available"))
    logger.info(f"Fetched {available_count}/{len(macro)} macroeconomic datasets")

    return macro
