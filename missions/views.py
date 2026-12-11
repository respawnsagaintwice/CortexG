from datetime import timedelta
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from missions.models import Mission, MissionEvent, UserProgress
from missions.recommender import MissionCandidate, recommend_missions

class RecommendMissionView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        energy_level = request.data.get("energy_level", "Medium")
        raw_missions = request.data.get("missions", [])
        candidates = [
            MissionCandidate(
                id=str(m.get("id", idx)),
                title=m["title"],
                rank=m.get("rank", "C"),
                difficulty=float(m.get("difficulty", 0.5)),
                priority=float(m.get("priority", 0.5)),
                urgency=float(m.get("urgency", 0.5)),
                affinity=float(m.get("affinity", 0.5)),
                status=m.get("status", "Available"),
                prereqs_done=bool(m.get("prereqs_done", True)),
            )
            for idx, m in enumerate(raw_missions, start=1)
        ]
        return Response(recommend_missions(candidates, energy_level=energy_level))


class MissionActionView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, mission_id):
        mission = get_object_or_404(Mission, id=mission_id, subtask__goal__user=request.user)
        action = request.data.get("action")
        rating = request.data.get("rating")

        if action not in ("start", "complete", "skip"):
            return Response({"error": "action must be start, complete, or skip"}, status=400)

        MissionEvent.objects.create(mission=mission, event_type=action, rating=rating)

        unlocked_ids = []
        if action == "start":
            mission.status = "In Progress"
            mission.save(update_fields=["status"])
        elif action == "skip":
            mission.status = "Skipped"
            mission.save(update_fields=["status"])
        elif action == "complete":
            mission.status = "Completed"
            mission.save(update_fields=["status"])

            # Award XP and update daily streak (FR-7.3)
            prog, _ = UserProgress.objects.get_or_create(user=request.user)
            prog.xp += mission.reward_xp
            prog.level = 1 + (prog.xp // 100)
            today = timezone.localdate()
            if prog.last_completed_date == today - timedelta(days=1):
                prog.streak_days += 1
            elif prog.last_completed_date != today:
                prog.streak_days = 1
            prog.last_completed_date = today
            prog.save()

            # Unlock dependent DAG missions whose prerequisites are all Completed
            for child_subtask in mission.subtask.unlocks.all():
                child_mission = getattr(child_subtask, "mission", None)
                if child_mission and child_mission.status == "Locked":
                    pending_prereqs = child_subtask.depends_on.exclude(mission__status="Completed").exists()
                    if not pending_prereqs:
                        child_mission.status = "Available"
                        child_mission.save(update_fields=["status"])
                        unlocked_ids.append(str(child_mission.id))

        prog, _ = UserProgress.objects.get_or_create(user=request.user)
        return Response({
            "mission_id": str(mission.id),
            "status": mission.status,
            "unlocked_mission_ids": unlocked_ids,
            "xp": prog.xp,
            "level": prog.level,
            "streak_days": prog.streak_days,
        })