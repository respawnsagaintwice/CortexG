from collections import deque
from dataclasses import dataclass
import json
import os
from typing import Callable
import urllib.request

@dataclass
class PlannedSubTask:
    title: str
    description: str
    criteria: str
    effort_min: int
    difficulty: float  # 0.0 (easiest) to 1.0 (hardest)
    depends_on: list[str]  # list of prerequisite sub-task titles


FALLBACK_TEMPLATE = [
    PlannedSubTask(
        title="Define the scope and deliverable",
        description="Write down the exact goal, deadline, and what 'done' looks like.",
        criteria="A 2-sentence target statement is written.",
        effort_min=10,
        difficulty=0.15,
        depends_on=[],
    ),
    PlannedSubTask(
        title="Create a rough outline or checklist",
        description="List the 3-5 main sections or steps needed to finish.",
        criteria="Outline has at least 3 bullet points.",
        effort_min=15,
        difficulty=0.25,
        depends_on=["Define the scope and deliverable"],
    ),
    PlannedSubTask(
        title="Complete the first small draft",
        description="Work on the easiest section for 20 minutes without editing.",
        criteria="First section draft saved.",
        effort_min=25,
        difficulty=0.50,
        depends_on=["Create a rough outline or checklist"],
    ),
    PlannedSubTask(
        title="Review, polish, and finalize",
        description="Check against requirements and fix obvious gaps.",
        criteria="Final version reviewed and ready to submit.",
        effort_min=20,
        difficulty=0.40,
        depends_on=["Complete the first small draft"],
    ),
]


def _topological_sort(tasks: list[PlannedSubTask]) -> list[PlannedSubTask]:
    """Kahn's algorithm: orders tasks and raises ValueError on cycles (FR-4.4)."""
    by_title = {t.title: t for t in tasks}
    in_degree = {t.title: 0 for t in tasks}
    adj = {t.title: [] for t in tasks}

    for t in tasks:
        for dep in t.depends_on:
            if dep not in by_title:
                raise ValueError(f"Unknown dependency: {dep}")
            adj[dep].append(t.title)
            in_degree[t.title] += 1

    queue = deque([title for title, deg in in_degree.items() if deg == 0])
    ordered: list[PlannedSubTask] = []

    while queue:
        curr = queue.popleft()
        ordered.append(by_title[curr])
        for nxt in adj[curr]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(ordered) != len(tasks):
        raise ValueError("Circular dependency detected in sub-tasks")
    return ordered


def validate_and_sort(raw_json: str) -> list[PlannedSubTask]:
    """Validates LLM JSON (3-12 tasks, unique titles, acyclic DAG)."""
    data = json.loads(raw_json)
    items = data.get("subtasks", data) if isinstance(data, dict) else data
    if not isinstance(items, list) or not (3 <= len(items) <= 12):
        raise ValueError("Expected 3 to 12 subtasks")

    tasks: list[PlannedSubTask] = []
    seen_titles: set[str] = set()
    for item in items:
        title = str(item["title"]).strip()
        if not title or title in seen_titles:
            raise ValueError(f"Invalid or duplicate title: {title}")
        seen_titles.add(title)
        tasks.append(
            PlannedSubTask(
                title=title,
                description=str(item.get("description", "")).strip(),
                criteria=str(item.get("criteria", "Completed")).strip(),
                effort_min=max(5, int(item.get("effort_min", 15))),
                difficulty=max(0.0, min(1.0, float(item.get("difficulty", 0.5)))),
                depends_on=[str(d).strip() for d in item.get("depends_on", [])],
            )
        )
    return _topological_sort(tasks)


def decompose_goal(
    goal_title: str,
    context: str = "",
    llm_caller: Callable[[str], str] | None = None,
) -> tuple[list[PlannedSubTask], bool]:
    """Calls LLM twice max; falls back to template on error/cycle (FR-4.5)."""
    # NFR-5: Treat user text strictly as data inside delimited tags
    prompt = (
        "Return ONLY valid JSON with key 'subtasks' (3-12 items). "
        "Each item needs: title, description, criteria, effort_min (int), "
        "difficulty (0.0-1.0), depends_on (list of prerequisite titles).\n"
        f"<goal>{goal_title}</goal>\n<context>{context}</context>"
    )

    if llm_caller is None:
        if os.getenv("LLM_API_KEY", "").strip() not in ("", "your-llm-key-here"):
            llm_caller = call_gemini
        else:
            return FALLBACK_TEMPLATE, True

    for _ in range(2):  # 1 initial try + 1 retry
        try:
            raw = llm_caller(prompt)
            return validate_and_sort(raw), False
        except Exception:
            continue

    return FALLBACK_TEMPLATE, True

def call_gemini(prompt: str) -> str:
    """Calls Gemini 2.5 Flash REST API using LLM_API_KEY from .env."""
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key or api_key == "your-llm-key-here":
        raise RuntimeError("LLM_API_KEY not configured")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.3,
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=9) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        return body["candidates"][0]["content"]["parts"][0]["text"]