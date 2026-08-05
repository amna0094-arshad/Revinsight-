"""Structured output contracts. The Report-Writer must emit a Report; every
Claim carries the snapshot_id and value it is based on, which is what makes the
Verifier's grounding check possible."""
from typing import Optional
from pydantic import BaseModel, Field


class Claim(BaseModel):
    """A single factual statement in the report, tied to its source snapshot."""
    metric_name: str
    snapshot_id: int = Field(..., description="Source snapshot this figure came from")
    value: float = Field(..., description="The figure asserted in the text")
    text: str = Field(..., description="Human-readable sentence containing the figure")


class Recommendation(BaseModel):
    text: str
    priority: str = Field("medium", pattern="^(low|medium|high)$")
    anomaly_snapshot_id: Optional[int] = None


class Report(BaseModel):
    headline: str
    claims: list[Claim] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)

    def summary_text(self) -> str:
        lines = [self.headline, ""]
        for c in self.claims:
            lines.append(f"- {c.text}  [snapshot #{c.snapshot_id}]")
        if self.recommendations:
            lines.append("")
            lines.append("Recommended actions:")
            for r in self.recommendations:
                lines.append(f"- ({r.priority}) {r.text}")
        return "\n".join(lines)
