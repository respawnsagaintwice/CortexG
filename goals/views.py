from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from goals.models import Goal, SubTask
from missions.models import Mission
from missions.ranking import rank_mission


class GoalListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        goals = Goal.objects.filter(user=request.user).prefetch_related("subtasks__mission").order_by("-created_at")
        data = []
        for g in goals:
            missions = []
            for st in g.subtasks.order_by("order"):
                m = getattr(st, "mission", None)
                missions.append({
                    "mission_id": str(m.id) if m else None,
                    "title": st.title,
                    "description": st.description,
                    "effort_min": st.effort_min,
                    "rank": m.rank if m else "C",
                    "reward_xp": m.reward_xp if m else 20,
                    "status": m.status if m else "Available",
                })
            data.append({
                "goal_id": str(g.id),
                "title": g.title,
                "priority": g.priority,
                "status": g.status,
                "missions": missions,
            })
        return Response({"goals": data})


class GoalAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        title = request.data.get("title", "").strip()
        subtasks_data = request.data.get("subtasks", [])
        if not title or not subtasks_data:
            return Response({"error": "title and subtasks are required"}, status=400)

        priority_str = request.data.get("priority", "medium")
        priority_num = {"low": 0.2, "medium": 0.5, "high": 0.9}.get(priority_str, 0.5)

        goal = Goal.objects.create(
            user=request.user,
            title=title,
            context=request.data.get("context", ""),
            priority=priority_str,
        )

        created_by_title = {}
        for idx, item in enumerate(subtasks_data, start=1):
            st = SubTask.objects.create(
                goal=goal,
                title=item["title"].strip(),
                description=item.get("description", ""),
                criteria=item.get("criteria", "Completed"),
                effort_min=int(item.get("effort_min", 15)),
                difficulty=float(item.get("difficulty", 0.5)),
                order=idx,
            )
            created_by_title[st.title] = (st, item.get("depends_on", []))

        created_missions = []
        for st_title, (st, deps) in created_by_title.items():
            for dep_title in deps:
                if dep_title in created_by_title:
                    st.depends_on.add(created_by_title[dep_title][0])

            ranked = rank_mission(st.difficulty, st.effort_min, priority_num)
            initial_status = "Locked" if st.depends_on.exists() else "Available"
            m = Mission.objects.create(
                subtask=st,
                rank=ranked.rank,
                difficulty=st.difficulty,
                reward_xp=ranked.reward_xp,
                status=initial_status,
            )
            created_missions.append({
                "mission_id": str(m.id),
                "title": st.title,
                "rank": m.rank,
                "reward_xp": m.reward_xp,
                "status": m.status,
            })

        return Response({"goal_id": str(goal.id), "missions": created_missions}, status=status.HTTP_201_CREATED)
