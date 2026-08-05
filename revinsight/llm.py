"""Provider-agnostic LLM access.

Design goal: the pipeline must run with zero external dependencies for grading
and demos, and transparently upgrade to a real model when an API key is present.

- If OPENAI_API_KEY / ANTHROPIC_API_KEY is set (or provider is forced), a real
  chat model is used via LangChain.
- Otherwise a deterministic MockLLM composes the narrative directly from the
  analysis results. No hallucinated numbers are possible in mock mode because
  the text is templated from the same figures the Verifier checks against.
"""
from __future__ import annotations
from . import config


def provider_in_use() -> str:
    p = config.LLM_PROVIDER
    if p == "mock":
        return "mock"
    if p == "openai" or (p == "auto" and config.OPENAI_API_KEY):
        return "openai"
    if p == "anthropic" or (p == "auto" and config.ANTHROPIC_API_KEY):
        return "anthropic"
    return "mock"


class NarrativeLLM:
    """Turns an analysis payload into report prose. Real or mock under one interface."""

    def __init__(self):
        self.provider = provider_in_use()
        self._model = None
        if self.provider in ("openai", "anthropic"):
            self._model = self._build_real_model()

    def _build_real_model(self):
        if self.provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=config.LLM_MODEL or "gpt-4o-mini", temperature=0)
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=config.LLM_MODEL or "claude-3-5-sonnet-latest", temperature=0)

    def write_headline(self, kpis: dict, anomalies: list, feedback: str | None) -> str:
        if self._model is None:
            n = len(anomalies)
            if n == 0:
                return "RevOps weekly brief: metrics within expected ranges."
            worst = max(anomalies, key=lambda a: abs(a["score"]))
            return (f"RevOps weekly brief: {n} anomaly(ies) detected — "
                    f"most notable in {worst['metric_name']}.")
        prompt = (
            "You are a RevOps analyst. Write a single-sentence executive headline. "
            f"KPIs: {kpis}. Anomalies: {anomalies}. "
            + (f"Reviewer feedback to address: {feedback}" if feedback else "")
        )
        return self._model.invoke(prompt).content.strip()
