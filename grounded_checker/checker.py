"""Deterministic, explainable claim checker for short policy answers.

This is a lightweight baseline, not a semantic entailment model. It uses
sentence-level token overlap and explicit contradiction patterns.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Iterable

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "and", "or", "in", "on", "at", "for", "by", "with", "from",
    "that", "this", "it", "as", "will", "shall", "may", "must", "can",
    "customer", "customers", "you", "your", "we", "our", "they", "their",
}

NEGATIONS = {"not", "no", "never", "cannot", "can't", "won't", "without", "neither"}
WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?", re.I)


@dataclass
class ClaimVerdict:
    claim: str
    verdict: str
    evidence: list[str]
    explanation: str
    score: float

    def to_dict(self) -> dict:
        return asdict(self)


def split_sentences(text: str) -> list[str]:
    """Split text into non-empty sentence-like claims."""
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+|[\n;]+", cleaned)
    return [part.strip(" \t-•") for part in parts if part.strip(" \t-•")]


def tokens(text: str) -> set[str]:
    return {
        word.lower()
        for word in WORD_RE.findall(text)
        if word.lower() not in STOPWORDS
    }


def _negated(text: str) -> bool:
    return bool(tokens(text) & NEGATIONS) or bool(
        re.search(r"\b(?:does|do|did|is|are|was|were)\s+not\b", text.lower())
    )


def _similarity(claim: str, sentence: str) -> float:
    claim_tokens, sentence_tokens = tokens(claim), tokens(sentence)
    if not claim_tokens:
        return 0.0
    # Coverage is directional: does the reference sentence cover the claim?
    return len(claim_tokens & sentence_tokens) / len(claim_tokens)


def _number_tokens(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))


def _find_evidence(claim: str, reference_sentences: list[str]) -> tuple[list[str], float]:
    ranked = sorted(
        ((_similarity(claim, sentence), sentence) for sentence in reference_sentences),
        reverse=True,
    )
    if not ranked:
        return [], 0.0
    best_score = ranked[0][0]
    evidence = [sentence for score, sentence in ranked if score >= max(0.35, best_score - 0.12)]
    return evidence[:2], best_score


def check_claim(claim: str, reference_text: str) -> ClaimVerdict:
    reference_sentences = split_sentences(reference_text)
    evidence, score = _find_evidence(claim, reference_sentences)

    if not evidence or score < 0.35:
        return ClaimVerdict(
            claim, "NOT_SUPPORTED", [],
            "No reference sentence has enough meaningful term overlap.", round(score, 3)
        )

    # Flag a likely contradiction when the best matching reference reverses polarity.
    claim_negated = _negated(claim)
    evidence_negated = any(_negated(sentence) for sentence in evidence)
    same_subject = score >= 0.5
    if same_subject and claim_negated != evidence_negated:
        return ClaimVerdict(
            claim, "CONTRADICTED", evidence,
            "The claim and its closest evidence appear to differ in negation; review the wording.",
            round(score, 3)
        )

    claim_numbers = _number_tokens(claim)
    evidence_numbers = set().union(*(_number_tokens(sentence) for sentence in evidence))
    if claim_numbers and not claim_numbers.issubset(evidence_numbers):
        return ClaimVerdict(
            claim, "PARTIALLY_SUPPORTED", evidence,
            "The topic overlaps, but one or more numeric details are absent from the evidence.",
            round(score, 3)
        )

    if score >= 0.72:
        return ClaimVerdict(
            claim, "SUPPORTED", evidence,
            "The reference contains strong lexical evidence for this claim.", round(score, 3)
        )

    return ClaimVerdict(
        claim, "PARTIALLY_SUPPORTED", evidence,
        "Some claim terms appear in the reference, but the match is incomplete.", round(score, 3)
    )


def check_answer(
    reference_text: str,
    answer: str,
    required_facts: Iterable[str] | None = None,
) -> dict:
    """Return a verdict for each answer claim and optional missing required facts."""
    claims = split_sentences(answer)
    verdicts = [check_claim(claim, reference_text).to_dict() for claim in claims]
    missing = []
    for fact in required_facts or []:
        result = check_claim(fact, reference_text)
        # A required fact is considered present only when answer overlap is high.
        answer_match = max((_similarity(fact, claim) for claim in claims), default=0.0)
        if answer_match < 0.72:
            missing.append({"fact": fact, "reference_evidence": result.evidence})

    return {
        "overall": (
            "REVIEW_REQUIRED"
            if any(v["verdict"] in {"NOT_SUPPORTED", "CONTRADICTED", "PARTIALLY_SUPPORTED"} for v in verdicts)
            else "GROUNDED"
        ),
        "claims": verdicts,
        "missing_required_facts": missing,
        "limitations": [
            "Lexical overlap is not the same as semantic entailment.",
            "Paraphrases may be missed, while keyword overlap may create false support.",
            "Negation detection is deliberately simple and needs human review.",
            "The checker does not resolve pronouns, dates, exceptions, or multi-sentence reasoning.",
        ],
    }
