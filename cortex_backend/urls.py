from django.contrib import admin
from django.urls import path
from intelligence.views import EnergyEstimateView, PlanDecomposeView
from missions.views import RecommendMissionView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from accounts.views import RegisterView, MeView
from goals.views import GoalListView, GoalAcceptView
from missions.views import MissionActionView
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/energy/", EnergyEstimateView.as_view(), name="api-energy"),
    path("api/plan/", PlanDecomposeView.as_view(), name="api-plan"),
    path("api/recommend/", RecommendMissionView.as_view(), name="api-recommend"),
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/auth/login/", TokenObtainPairView.as_view(), name="auth-login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("api/auth/me/", MeView.as_view(), name="auth-me"),
    path("api/goals/", GoalListView.as_view(), name="goal-list"),
    path("api/goals/accept/", GoalAcceptView.as_view(), name="goal-accept"),
    path("api/missions/<uuid:mission_id>/action/", MissionActionView.as_view(), name="mission-action"),
]
