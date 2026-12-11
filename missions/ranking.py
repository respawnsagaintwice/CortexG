from dataclasses import dataclass

RANK_XP = {
    "S": 100,
    "A": 80,
    "B": 65,
    "C": 50,
    "D": 35,
    "E": 20,
    "F": 10,
}


@dataclass
class RankedMission:
    rank: str
    score: float
    reward_xp: int
    reason: str


def rank_mission(
    difficulty: float,
    effort_min: int,
    priority: float = 0.5,
    xp_table: dict[str, int] | None = None,
) -> RankedMission:
    """SRS Section 8.3: M = 0.5*D + 0.3*T + 0.2*P."""
    d = max(0.0, min(1.0, float(difficulty)))
    t = max(0.0, min(1.0, float(effort_min) / 120.0))  # normalize against 2h max
    p = max(0.0, min(1.0, float(priority)))

    m_score = round(0.5 * d + 0.3 * t + 0.2 * p, 3)

    if m_score >= 0.90:
        rank = "S"
    elif m_score >= 0.75:
        rank = "A"
    elif m_score >= 0.60:
        rank = "B"
    elif m_score >= 0.45:
        rank = "C"
    elif m_score >= 0.30:
        rank = "D"
    elif m_score >= 0.15:
        rank = "E"
    else:
        rank = "F"

    xp_map = xp_table or RANK_XP
    reason = f"Rank {rank} (M={m_score}) from difficulty={d:.2f}, effort={effort_min}m, priority={p:.2f}."
    return RankedMission(rank=rank, score=m_score, reward_xp=xp_map[rank], reason=reason)
