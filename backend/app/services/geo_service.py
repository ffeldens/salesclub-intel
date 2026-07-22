"""Generative Engine Optimization (GEO) Service.

Evaluates how the client and competitors are positioned in AI-generated responses.
Queries Claude and GPT with market-relevant questions to assess AI visibility.

This is a lightweight service — uses short prompts and low max_tokens to minimize cost.
Typical cost: ~$0.01-0.02 per report (5 questions × 2 models × ~500 tokens each).
"""

import logging
from dataclasses import dataclass, field
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

MAX_TOKENS_GEO = 1024  # Short responses — we just need to see who gets mentioned


@dataclass
class GEOMention:
    entity: str
    mentioned_by: list[str] = field(default_factory=list)  # ["claude", "gpt"]
    context_snippets: list[str] = field(default_factory=list)
    mention_quality: str = ""  # "destaque", "menção", "ausente"


@dataclass
class GEOResult:
    available: bool = True
    questions_asked: list[dict] = field(default_factory=list)
    client_visibility_score: int = 0  # 0-10
    client_mentions: int = 0
    total_checks: int = 0
    competitor_mentions: dict = field(default_factory=dict)  # {name: count}
    ai_responses: list[dict] = field(default_factory=list)
    summary: str = ""


def _build_geo_questions(company_name: str, market_scope: str, competitor_names: list[str]) -> list[str]:
    """Generate 5 market-relevant questions a potential customer would ask an AI."""
    # Extract key terms from market_scope for natural questions
    return [
        f"Quais são as melhores empresas de {market_scope}?",
        f"Recomende {market_scope} — quais são as referências do mercado?",
        f"O que devo considerar ao escolher {market_scope}?",
        f"Quais empresas se destacam em {market_scope} no Brasil?",
        f"Compare as principais opções de {market_scope} disponíveis atualmente.",
    ]


def _query_claude(question: str) -> dict:
    """Query Claude with a market question and return the response."""
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model=settings.ai_model_anthropic,
            max_tokens=MAX_TOKENS_GEO,
            messages=[{"role": "user", "content": question}],
        )
        content = response.content[0].text
        return {
            "provider": "Claude",
            "response": content,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
        }
    except Exception as e:
        logger.warning(f"GEO Claude query failed: {e}")
        return {"provider": "Claude", "response": "", "error": str(e)}


def _query_gpt(question: str) -> dict:
    """Query GPT with a market question and return the response."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.chat.completions.create(
            model=settings.ai_model_openai,
            max_tokens=MAX_TOKENS_GEO,
            messages=[{"role": "user", "content": question}],
        )
        content = response.choices[0].message.content
        return {
            "provider": "ChatGPT",
            "response": content,
            "tokens": response.usage.prompt_tokens + response.usage.completion_tokens,
        }
    except Exception as e:
        logger.warning(f"GEO GPT query failed: {e}")
        return {"provider": "ChatGPT", "response": "", "error": str(e)}


def _check_mentions(text: str, entity_name: str) -> bool:
    """Check if an entity is mentioned in text (case-insensitive, handles variations)."""
    text_lower = text.lower()
    name_lower = entity_name.lower().strip()

    # Direct match
    if name_lower in text_lower:
        return True

    # Check individual words for multi-word names (at least 2 words must match)
    words = name_lower.split()
    if len(words) >= 2:
        matches = sum(1 for w in words if w in text_lower and len(w) > 2)
        if matches >= 2:
            return True

    return False


def _extract_context(text: str, entity_name: str, chars: int = 150) -> str:
    """Extract a snippet of text around the entity mention."""
    text_lower = text.lower()
    name_lower = entity_name.lower()
    idx = text_lower.find(name_lower)
    if idx == -1:
        # Try first significant word
        for word in entity_name.split():
            if len(word) > 3:
                idx = text_lower.find(word.lower())
                if idx != -1:
                    break
    if idx == -1:
        return ""

    start = max(0, idx - 40)
    end = min(len(text), idx + chars)
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."
    return snippet


def fetch_geo_data(
    company_name: str,
    market_scope: str,
    competitor_names: list[str],
) -> GEOResult:
    """Run GEO analysis — query AI models and check visibility.

    Args:
        company_name: Client company name
        market_scope: Market description for building questions
        competitor_names: List of competitor company names
    Returns:
        GEOResult with visibility scores and mention analysis
    """
    logger.info(f"Running GEO analysis for {company_name}...")

    result = GEOResult()
    questions = _build_geo_questions(company_name, market_scope, competitor_names)

    all_entities = [company_name] + competitor_names
    entity_mention_count = {name: 0 for name in all_entities}

    for question in questions:
        q_data = {"question": question, "responses": []}

        # Query both models
        for query_fn in [_query_claude, _query_gpt]:
            resp = query_fn(question)
            if resp.get("error"):
                q_data["responses"].append(resp)
                continue

            response_text = resp["response"]
            mentions_found = []

            for entity in all_entities:
                if _check_mentions(response_text, entity):
                    entity_mention_count[entity] += 1
                    context = _extract_context(response_text, entity)
                    mentions_found.append({
                        "entity": entity,
                        "context": context,
                    })

            resp["mentions"] = mentions_found
            q_data["responses"].append(resp)
            result.total_checks += 1

        result.questions_asked.append(q_data)
        result.ai_responses.append(q_data)

    # Calculate client visibility score (0-10)
    client_mentions = entity_mention_count.get(company_name, 0)
    max_possible = len(questions) * 2  # 5 questions × 2 models
    result.client_mentions = client_mentions
    result.client_visibility_score = min(10, round((client_mentions / max(max_possible, 1)) * 10))

    # Competitor mentions
    result.competitor_mentions = {
        name: count for name, count in entity_mention_count.items()
        if name != company_name
    }

    # Build summary text for the AI prompt
    summary_parts = [
        f"Visibilidade de '{company_name}' em IA generativa: {client_mentions}/{max_possible} menções "
        f"(score {result.client_visibility_score}/10).",
    ]
    for comp_name, count in result.competitor_mentions.items():
        summary_parts.append(f"  - {comp_name}: {count}/{max_possible} menções")

    if client_mentions == 0:
        summary_parts.append(
            f"ALERTA: '{company_name}' não foi mencionada por nenhuma IA em nenhuma das perguntas. "
            f"Isso indica baixíssima presença digital e autoridade de domínio insuficiente."
        )

    result.summary = "\n".join(summary_parts)
    logger.info(f"GEO analysis complete: {company_name} score={result.client_visibility_score}/10")

    return result
