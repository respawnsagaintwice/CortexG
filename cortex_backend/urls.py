from django.contrib import admin
from django.urls import path
from intelligence.views import EnergyEstimateView, PlanDecomposeView
from missions.views import RecommendMissionView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/energy/", EnergyEstimateView.as_view(), name="api-energy"),
    path("api/plan/", PlanDecomposeView.as_view(), name="api-plan"),
    path("api/recommend/", RecommendMissionView.as_view(), name="api-recommend"),
]
