"""Shared data types. Tools return ToolResult; data problems are DataIssue; every figure is a Fact."""
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high"]
Scalar = bool | int | float | str | list[str] | None


# Standard data-quality dimensions (DAMA / ISO 25012) each issue kind belongs to.
DIMENSION_OF = {
    "duplicate_primary_key": "uniqueness", "duplicate_business_key": "uniqueness", "conflicting_duplicate": "uniqueness",
    "missing_month": "completeness", "no_usage_data": "completeness", "no_contract_coverage": "completeness",
    "short_history": "completeness",
    "status_date_conflict": "consistency", "arr_mismatch": "consistency", "customer_since_conflict": "consistency",
    "stale_crm_opportunity": "timeliness",
    "unparseable_value": "validity",
}


class DataIssue(BaseModel):
    """A data problem found in code. Shown in 'Data gaps and confidence'; drives computed confidence."""
    kind: str                      # e.g. duplicate_business_key, missing_month, short_history
    severity: Severity
    dimension: str = ""            # filled from DIMENSION_OF when not given
    message: str                   # plain-language, no invented numbers
    table: str
    source_ids: list[str] = Field(default_factory=list)
    client_id: str | None = None
    sections: list[str] = Field(default_factory=list)  # briefing sections this issue affects

    def model_post_init(self, __context) -> None:
        if not self.dimension:
            self.dimension = DIMENSION_OF.get(self.kind, "other")


class Fact(BaseModel):
    """One figure or statement computed by code. The writer refers to it only as {{F<n>}}."""
    key: str                       # stable name within a tool, e.g. "notice_deadline_days"
    label: str                     # human description for the writer
    value: Scalar
    unit: str = ""
    display: str                   # exact text substituted into the briefing
    source_ids: list[str] = Field(default_factory=list)  # e.g. ["contracts:K-0002"]
    fact_id: str | None = None     # "F<n>", assigned by the fact store
    tool_call_id: str | None = None


class ToolResult(BaseModel):
    tool: str
    call_id: str                   # e.g. "usage_trend#1"; citations use [calc:<call_id>]
    client_id: str
    facts: list[Fact] = Field(default_factory=list)
    issues: list[DataIssue] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)
    data: dict = Field(default_factory=dict)  # structured detail kept in evidence.json
    none_found: bool = False       # explicit "nothing to report" (invariant 7)
    note: str = ""                 # e.g. "No meeting notes found for this client."
