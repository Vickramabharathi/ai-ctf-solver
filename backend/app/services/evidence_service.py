"""
============================================
Evidence Service
============================================
Categorizes, weights, scores, and aggregates technical evidence
collected from all analysis plugins for downstream AI reasoning.
============================================
"""


from app.analysis.base import EvidenceItem, IndicatorItem
from app.database.models.evidence import Evidence
from app.database.repositories.unit_of_work import AbstractUnitOfWork


class EvidenceService:
    """Service managing evidence creation, scoring, and correlation."""

    SEVERITY_WEIGHTS = {
        "INFO": 1.0,
        "LOW": 3.0,
        "MEDIUM": 5.0,
        "HIGH": 8.0,
        "CRITICAL": 10.0,
    }

    @classmethod
    def calculate_severity_weight(cls, severity: str) -> float:
        """Returns standard numeric weight corresponding to a severity tier."""
        return cls.SEVERITY_WEIGHTS.get(severity.upper(), 1.0)

    @classmethod
    async def record_evidence(
        cls,
        uow: AbstractUnitOfWork,
        job_id: int,
        evidence_items: list[EvidenceItem],
        file_id: int | None = None,
    ) -> list[Evidence]:
        """
        Persists a batch of structured evidence items into the database.
        """
        records: list[Evidence] = []
        for item in evidence_items:
            weight = cls.calculate_severity_weight(item.severity) * (item.confidence / 100.0)
            rec = await uow.evidence.create(
                job_id=job_id,
                file_id=file_id,
                category=item.category.upper(),
                title=item.title,
                description=item.description,
                raw_data=item.raw_data,
                severity=item.severity.upper(),
                weight=round(weight, 2),
                confidence=round(item.confidence, 2),
            )
            records.append(rec)
        return records

    @classmethod
    def create_flag_evidence(cls, indicator: IndicatorItem) -> EvidenceItem:
        """Generates a critical evidence item for a captured CTF flag."""
        return EvidenceItem(
            category="STEGO",
            title=f"Discovered Flag: {indicator.value[:40]}...",
            description=f"Identified potential CTF flag match in target: '{indicator.value}'",
            raw_data={"flag": indicator.value, "context": indicator.context},
            severity="CRITICAL",
            weight=10.0,
            confidence=100.0,
        )
