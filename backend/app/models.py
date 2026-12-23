from pydantic import BaseModel, Field, model_validator
from typing import Literal

class BuyerEnvelope(BaseModel):
    max_total_price: float = Field(gt=0)
    min_delivery_days: int = Field(ge=1)
    max_delivery_days: int = Field(ge=1)
    min_sla_penalty_pct: float = Field(ge=0, le=100)
    max_sla_penalty_pct: float = Field(ge=0, le=100)
    payment_terms_days: int = Field(ge=0, le=180)
    batna_price: float = Field(gt=0)
    @model_validator(mode="after")
    def valid_ranges(self):
        if self.min_delivery_days > self.max_delivery_days: raise ValueError("Invalid buyer delivery range")
        if self.min_sla_penalty_pct > self.max_sla_penalty_pct: raise ValueError("Invalid buyer SLA range")
        return self

class SupplierEnvelope(BaseModel):
    min_total_price: float = Field(gt=0)
    min_delivery_days: int = Field(ge=1)
    max_delivery_days: int = Field(ge=1)
    min_sla_penalty_pct: float = Field(ge=0, le=100)
    max_sla_penalty_pct: float = Field(ge=0, le=100)
    payment_terms_days: int = Field(ge=0, le=180)
    batna_price: float = Field(gt=0)
    @model_validator(mode="after")
    def valid_ranges(self):
        if self.min_delivery_days > self.max_delivery_days: raise ValueError("Invalid supplier delivery range")
        if self.min_sla_penalty_pct > self.max_sla_penalty_pct: raise ValueError("Invalid supplier SLA range")
        return self

class NegotiationRequest(BaseModel):
    negotiation_id: str = Field(min_length=3, max_length=64)
    item_name: str = Field(min_length=2, max_length=120)
    quantity: int = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    buyer: BuyerEnvelope
    supplier: SupplierEnvelope
    max_rounds: int = Field(default=8, ge=1, le=20)

class Proposal(BaseModel):
    round: int
    price: float
    delivery_days: int
    sla_penalty_pct: float
    payment_terms_days: int
    proposed_by: Literal["buyer", "supplier"]
    status: Literal["accepted", "rejected", "countered"]
    reason: str

class NegotiationResult(BaseModel):
    negotiation_id: str
    outcome: Literal["agreement", "deadlock", "policy_blocked"]
    agreed_terms: dict | None
    rounds: list[Proposal]
    audit_log: list[dict]
    message: str
