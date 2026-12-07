from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


VerdictType = Literal["Correct", "Partly Correct", "Wrong", "Unverifiable"]
RiskLevelType = Literal["High", "Medium", "Low"]
ReviewDecisionType = Literal[
    "Approve Answer",
    "Reject Answer",
    "Edit Answer",
    "Mark as Not Found",
    "Request More Information",
]


class EvidenceItem(BaseModel):
    quote: str = Field(..., min_length=1)
    document: str = Field(..., min_length=1)
    page: Optional[int] = None
    clause_id: Optional[str] = None


class GroundedQAResponse(BaseModel):
    """Strict structured JSON schema required by Case Study Section 12."""
    question: str
    answer: str
    evidence: List[EvidenceItem] = Field(default_factory=list)
    confidence: int = Field(..., ge=0, le=100)
    verdict: VerdictType
    review_required: bool
    reason: str
    disclaimer: str = "This is document-based information, not legal advice."


class AskQuestionRequest(BaseModel):
    doc_id: int
    question: str = Field(..., min_length=2, max_length=1000)


class ReviewActionRequest(BaseModel):
    decision: ReviewDecisionType
    comments: str = ""
    edited_answer: Optional[str] = None


class PromptUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    role_block: str
    context_block: str
    task_block: str
    constraints_block: str
    examples_block: str
    format_block: str
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    change_note: str = "Updated prompt building blocks"


class ReliabilityTestRequest(BaseModel):
    doc_id: int
    question: str = Field(..., min_length=2, max_length=500)
    runs: int = Field(default=10, ge=1, le=20)


class RunTestsRequest(BaseModel):
    doc_id: Optional[int] = None


class ToolTestEntryRequest(BaseModel):
    tool_name: str = Field(..., min_length=2, max_length=120)
    question: str = Field(..., min_length=2, max_length=500)
    observed_answer: str = Field(..., min_length=1, max_length=2000)
    cited_quote: str = ""
    verdict: VerdictType = "Correct"
    latency_ms: Optional[int] = Field(default=None, ge=0)
    notes: str = ""


class ToolComparisonUpdateRequest(BaseModel):
    observed_notes: Optional[str] = None
    accuracy: Optional[str] = None
    context_window: Optional[str] = None
    speed: Optional[str] = None
    cost: Optional[str] = None
    privacy: Optional[str] = None
    integration: Optional[str] = None
    citation_support: Optional[str] = None


class ImprovementCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    previous_version: str
    changed_feature: str
    new_version: str
    time_without_ai_sec: Optional[float] = Field(default=None, ge=0)
    time_with_ai_sec: Optional[float] = Field(default=None, ge=0)
    quality_before: Optional[float] = Field(default=None, ge=0, le=100)
    quality_after: Optional[float] = Field(default=None, ge=0, le=100)
    measured_results: str
    what_improved: str
    remaining_limitations: str


class ResponsibleAIUpdateRequest(BaseModel):
    status: Literal["Pass", "Needs Attention", "Fail", "Pending"]
    notes: str
    criteria: Optional[str] = None
    mitigation: Optional[str] = None


class SettingsUpdateRequest(BaseModel):
    mode: Optional[Literal["demo", "llm"]] = None
    openai_base_url: Optional[str] = None
    openai_model: Optional[str] = None
    openai_embedding_model: Optional[str] = None
    openai_api_key: Optional[str] = None
    high_confidence_threshold: Optional[int] = Field(default=None, ge=60, le=100)
    medium_confidence_threshold: Optional[int] = Field(default=None, ge=20, le=84)
    auto_escalate_conflicts: Optional[bool] = None

