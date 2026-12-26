from pydantic import BaseModel, ConfigDict, Field

CLASSIFICATION_RANK = {
    "unclassified": 0,
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}


class Principal(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    subject: str = Field(min_length=1, max_length=255)
    tenant_id: str = Field(min_length=1, max_length=255)
    roles: frozenset[str] = frozenset()
    department: str | None = Field(default=None, max_length=255)
    clearance: str = "public"

    @property
    def clearance_rank(self) -> int:
        return CLASSIFICATION_RANK.get(self.clearance.casefold(), -1)

    def can_read_classification(self, classification: str) -> bool:
        rank = CLASSIFICATION_RANK.get(classification.casefold(), -1)
        return rank >= 0 and self.clearance_rank >= rank
