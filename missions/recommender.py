from dataclasses import dataclass

ENERGY_TARGET = {"Low": 0.2, "Medium": 0.5, "High": 0.8}


@dataclass
class MissionCandidate:
    id: str
    title: str
    rank: str
    difficulty: float
    priority: float       # 0.0 to 1.0
    urgency: float        # 0.0 to 1.0 (higher = closer deadline)
    affinity: float       # 0.0 to 1.0 (default 0.5)
    status: str           # Locked, Available, In Progress, Completed, Skipped
    prereqs_done: bool    # True only if all prerequisite missions are Completed


def recommend_missions(
    candidates: list[MissionCandidate],
    energy_level: str = "Medium",
) -> dict:
    """SRS Section 8.4: Score = 0.40*Fit + 0.25*Priority + 0.20*Urgency + 0.15*Affinity."""
    target = ENERGY_TARGET.get(energy_level, 0.5)

    # FR-6.2 & TC-4: Only Available missions with all prerequisites completed
    eligible = [
        m for m in candidates
        if m.status == "Available" and m.prereqs_done
    ]

    scored = []
    for m in eligible:
        fit = 1.0 - abs(m.difficulty - target)
        score = round(
            0.40 * fit + 0.25 * m.priority + 0.20 * m.urgency + 0.15 * m.affinity,
            4,
        )
        reason = (
            f"Recommended '{m.title}' (Rank {m.rank}) because it matches your "
            f"{energy_level} energy (Fit={fit:.2f}, Score={score:.2f})."
        )
        scored.append((score, m, reason))

    scored.sort(key=lambda item: item[0], reverse=True)

    if not scored:
        return {"recommended": None, "alternatives": [], "reason": "No eligible missions available."}

    top_score, top_m, top_reason = scored[0]
    alternatives = [
        {"id": m.id, "title": m.title, "rank": m.rank, "score": s}
        for s, m, _ in scored[1:3]
    ]
    return {
        "recommended": {"id": top_m.id, "title": top_m.title, "rank": top_m.rank, "score": top_score},
        "alternatives": alternatives,
        "reason": top_reason,
    }
