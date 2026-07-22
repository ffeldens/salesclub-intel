"""AI Provider abstraction — Claude (primary) with OpenAI fallback."""

import json
import logging
from dataclasses import dataclass
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class AIResponse:
    content: str
    provider: str  # "anthropic" or "openai"
    input_tokens: int
    output_tokens: int
    cost_usd: float
    was_truncated: bool = False


def _calculate_cost(provider: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost in USD based on token usage."""
    if provider == "anthropic":
        return (input_tokens / 1_000_000 * settings.cost_anthropic_input +
                output_tokens / 1_000_000 * settings.cost_anthropic_output)
    else:
        return (input_tokens / 1_000_000 * settings.cost_openai_input +
                output_tokens / 1_000_000 * settings.cost_openai_output)


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=2, max=10))
def _call_anthropic(system_prompt: str, user_prompt: str) -> AIResponse:
    """Call Anthropic Claude API."""
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.ai_model_anthropic,
        max_tokens=16384,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    # Coleta o texto de TODOS os blocos de texto (robusto a modelos que retornam
    # blocos não-texto, ex.: 'thinking', antes do texto — caso contrário
    # response.content[0].text pode vir None e quebrar o parser).
    text_parts = [
        (getattr(b, "text", "") or "")
        for b in (response.content or [])
        if getattr(b, "type", None) == "text"
    ]
    content = "".join(text_parts).strip()
    if not content:
        blocks = [getattr(b, "type", None) for b in (response.content or [])]
        logger.warning(
            f"Anthropic retornou sem conteúdo de texto (stop_reason={response.stop_reason}, "
            f"blocos={blocks}). Vai tentar o fallback."
        )
        raise ValueError("Anthropic response has no text content")

    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    cost = _calculate_cost("anthropic", input_tokens, output_tokens)
    was_truncated = response.stop_reason == "max_tokens"

    if was_truncated:
        logger.warning(
            f"Anthropic response truncated (stop_reason=max_tokens, "
            f"output_tokens={output_tokens}). Response may be incomplete."
        )

    return AIResponse(
        content=content,
        provider="anthropic",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        was_truncated=was_truncated,
    )


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=2, max=10))
def _call_openai(system_prompt: str, user_prompt: str) -> AIResponse:
    """Call OpenAI GPT API."""
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.ai_model_openai,
        max_tokens=16384,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    content = response.choices[0].message.content
    if not content:
        logger.warning(
            f"OpenAI retornou sem conteúdo (finish_reason={response.choices[0].finish_reason})."
        )
        raise ValueError("OpenAI response has no content")
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    cost = _calculate_cost("openai", input_tokens, output_tokens)
    was_truncated = response.choices[0].finish_reason == "length"

    if was_truncated:
        logger.warning(
            f"OpenAI response truncated (finish_reason=length, "
            f"output_tokens={output_tokens}). Response may be incomplete."
        )

    return AIResponse(
        content=content,
        provider="openai",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        was_truncated=was_truncated,
    )


def generate_with_fallback(system_prompt: str, user_prompt: str) -> AIResponse:
    """
    Call primary AI provider; fall back to secondary on failure.
    Returns AIResponse with content, token counts, and cost.
    """
    primary = settings.ai_primary_provider

    try:
        if primary == "anthropic":
            logger.info("Calling Anthropic Claude (primary)...")
            return _call_anthropic(system_prompt, user_prompt)
        else:
            logger.info("Calling OpenAI (primary)...")
            return _call_openai(system_prompt, user_prompt)
    except Exception as e:
        logger.warning(f"Primary provider ({primary}) failed: {e}. Trying fallback...")

    # Fallback
    try:
        if primary == "anthropic":
            logger.info("Calling OpenAI (fallback)...")
            return _call_openai(system_prompt, user_prompt)
        else:
            logger.info("Calling Anthropic Claude (fallback)...")
            return _call_anthropic(system_prompt, user_prompt)
    except Exception as e:
        logger.error(f"Both AI providers failed: {e}")
        raise RuntimeError(f"Falha em ambos os provedores de IA: {e}")
