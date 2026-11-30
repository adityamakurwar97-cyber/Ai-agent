"""Apply transparent quality thresholds and deterministic ordering."""

from .llm import Rating


def total(row: Rating) -> int:
    """Add three equally weighted scores, for a maximum of 30."""
    return row.credibility + row.recency + row.relevance


def rank(rows: list[Rating]) -> list[Rating]:
    """Reject spam and weak matches, then break ties by relevance and credibility."""
    kept = (r for r in rows if not r.spam and r.credibility >= 5
            and r.relevance >= 6 and total(r) >= 18)
    return sorted(kept, key=lambda r: (-total(r), -r.relevance, -r.credibility, r.id))
