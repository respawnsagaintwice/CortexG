import re
from dataclasses import dataclass

FATIGUE_WORDS = {
    "tired", "exhausted", "drained", "sleepy", "burnout", "burned",
    "overwhelmed", "stressed", "stuck", "behind", "anxious", "lazy",
    "unfocused", "foggy", "headache", "heavy", "cant", "cannot", "hard",
}
DRIVE_WORDS = {
    "ready", "energized", "focused", "pumped", "excited", "motivated",
    "fresh", "sharp", "clear", "productive", "great", "good", "strong",
    "fast", "eager", "confident",
}
POSITIVE_WORDS = {"good", "great", "nice", "happy", "ready", "easy", "well", "love", "ok", "okay"}
NEGATIVE_WORDS = {"bad", "terrible", "awful", "hate", "worst", "tired", "exhausted", "overwhelmed", "stressed", "behind", "hard"}

LEVEL_TO_NUM = {"Low": 0.2, "Medium": 0.5, "High": 0.8}


@dataclass
class EnergyResult:
    level: str
    score: float
    confidence: float
    source: str
    needs_confirmation: bool


def _normalize(text: str) -> list[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return [tok for tok in cleaned.split() if tok]


def _sentiment_norm(tokens: list[str]) -> float:
    if not tokens:
        return 0.5
    pos = sum(1 for t in tokens if t in POSITIVE_WORDS)
    neg = sum(1 for t in tokens if t in NEGATIVE_WORDS)
    raw = (pos - neg) / max(len(tokens), 1)  # in [-1, 1]
    return max(0.0, min(1.0, (raw + 1.0) / 2.0))


def _cue_score(text: str, tokens: list[str]) -> float:
    if not tokens:
        return 0.5
    fatigue = sum(1 for t in tokens if t in FATIGUE_WORDS)
    drive = sum(1 for t in tokens if t in DRIVE_WORDS)
    # Start neutral (0.5); drive pushes up, fatigue pushes down
    score = 0.5 + 0.22 * drive - 0.25 * fatigue
    if "..." in text:
        score -= 0.05
    if "!" in text and drive > fatigue:
        score += 0.05
    return max(0.0, min(1.0, score))


def _history_score(recent_levels: list[str] | None) -> float:
    if not recent_levels:
        return 0.5
    vals = [LEVEL_TO_NUM.get(lvl, 0.5) for lvl in recent_levels[:5]]
    return sum(vals) / len(vals)


def estimate_energy(
    text: str = "",
    recent_levels: list[str] | None = None,
    manual_override: str | None = None,
) -> EnergyResult:
    # FR-3.3: Manual input always wins
    if manual_override in LEVEL_TO_NUM:
        return EnergyResult(
            level=manual_override,
            score=LEVEL_TO_NUM[manual_override],
            confidence=1.0,
            source="manual",
            needs_confirmation=False,
        )

    tokens = _normalize(text)
    s_norm = _sentiment_norm(tokens)
    c = _cue_score(text, tokens)
    h = _history_score(recent_levels)

    # SRS Section 8.1: E = 0.5*s_norm + 0.3*c + 0.2*h
    e_score = round(0.5 * s_norm + 0.3 * c + 0.2 * h, 3)

    if e_score < 0.35:
        level = "Low"
    elif e_score <= 0.65:
        level = "Medium"
    else:
        level = "High"

    # Confidence is higher when far from thresholds (0.35 and 0.65)
    dist = min(abs(e_score - 0.35), abs(e_score - 0.65))
    confidence = round(min(1.0, 0.35 + dist * 2.2), 2)

    return EnergyResult(
        level=level,
        score=e_score,
        confidence=confidence,
        source="auto",
        needs_confirmation=confidence < 0.5,
    )
