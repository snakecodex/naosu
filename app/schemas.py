"""Pydantic models of the Naosu API, version 1 (contract: docs/api.md)."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Category(StrEnum):
    ELECTRICAL = "electrical"
    PLUMBING = "plumbing"
    HEATING_COOLING = "heating_cooling"
    APPLIANCES = "appliances"
    FURNITURE = "furniture"
    IT_NETWORK = "it_network"
    OTHER = "other"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Status(StrEnum):
    NEW = "new"
    SUGGESTED = "suggested"
    CLASSIFIED = "classified"


class Decision(StrEnum):
    APPROVE = "approve"
    CORRECT = "correct"


# Text fields: surrounding whitespace is trimmed, then the length is checked.
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
Location = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]


class TicketCreate(BaseModel):
    """Body of POST /tickets."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    description: Description
    location: Location


class Suggestion(BaseModel):
    """Classification proposed by the AI. In Sprint 1 the last two fields are null."""

    category: Category
    priority: Priority
    suggested_action: str | None = None
    instruction_id: str | None = None


class Classification(Suggestion):
    """Classification decided by a human: the suggestion fields plus the decision."""

    decision: Decision
    decided_at: datetime


class Ticket(BaseModel):
    """Ticket returned by every endpoint."""

    id: int
    title: str
    description: str
    location: str
    status: Status
    created_at: datetime
    suggestion: Suggestion | None = None
    classification: Classification | None = None


class ApproveDecision(BaseModel):
    """Body {"decision": "approve"}: the classification is a copy of the suggestion."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve"]


class CorrectDecision(BaseModel):
    """Body with a corrected category and priority."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["correct"]
    category: Category
    priority: Priority
    # Sprint 1: only omitted or null; any other value gives 422.
    suggested_action: None = None
    instruction_id: None = None


DecisionRequest = Annotated[
    ApproveDecision | CorrectDecision, Field(discriminator="decision")
]
