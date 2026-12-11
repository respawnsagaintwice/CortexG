from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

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
