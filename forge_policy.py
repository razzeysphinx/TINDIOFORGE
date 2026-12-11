"""Fail-closed resource review policy. No third-party execution."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Review:
    license_class: str
    license_evidence: str
    security_evidence: str
    test_evidence: str
    reviewer: str

def eligible(review: Review) -> bool:
    return review.license_class in {"commercial-reuse", "attribution-required"} and all(
        isinstance(value, str) and bool(value.strip())
        for value in (review.license_evidence, review.security_evidence,
                      review.test_evidence, review.reviewer)
    )
