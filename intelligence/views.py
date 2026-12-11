from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from intelligence.energy import estimate_energy
from intelligence.planner import decompose_goal
from missions.ranking import rank_mission


class EnergyEstimateView(APIView):
    permission_classes = [AllowAny]  # Switch to [IsAuthenticated] once Dev 1 merges JWT

    def post(self, request):
        text = request.data.get("text", "")
        manual_override = request.data.get("manual_override")
        recent_levels = request.data.get("recent_levels", [])

        res = estimate_energy(
            text=text,
            recent_levels=recent_levels,
            manual_override=manual_override,
        )
        return Response({
            "level": res.level,
            "score": res.score,
            "confidence": res.confidence,
            "source": res.source,
            "needs_confirmation": res.needs_confirmation,
        })


class PlanDecomposeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        goal_title = request.data.get("goal_title", "").strip()
        if not goal_title:
            return Response({"error": "goal_title is required"}, status=400)

        context = request.data.get("context", "")
        priority = float(request.data.get("priority", 0.5))

        subtasks, fallback_used = decompose_goal(goal_title=goal_title, context=context)

        ranked_subtasks = []
        for idx, st in enumerate(subtasks, start=1):
            ranked = rank_mission(
                difficulty=st.difficulty,
                effort_min=st.effort_min,
                priority=priority,
            )
            ranked_subtasks.append({
                "order": idx,
                "title": st.title,
                "description": st.description,
                "criteria": st.criteria,
                "effort_min": st.effort_min,
                "difficulty": st.difficulty,
                "depends_on": st.depends_on,
                "rank": ranked.rank,
                "reward_xp": ranked.reward_xp,
                "rank_reason": ranked.reason,
            })

        return Response({
            "goal_title": goal_title,
            "fallback_used": fallback_used,
            "subtasks": ranked_subtasks,
        })
