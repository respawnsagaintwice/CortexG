from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from missions.models import UserProgress


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username", "").strip()
        email = request.data.get("email", "").strip()
        password = request.data.get("password", "")

        if not username or not password:
            return Response({"error": "username and password are required"}, status=400)
        if User.objects.filter(username=username).exists():
            return Response({"error": "username already taken"}, status=400)

        # FR-1.2: create_user stores salted password hash automatically
        user = User.objects.create_user(username=username, email=email, password=password)
        UserProgress.objects.create(user=user)
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": {"id": user.id, "username": user.username, "email": user.email},
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prog, _ = UserProgress.objects.get_or_create(user=request.user)
        return Response({
            "username": request.user.username,
            "email": request.user.email,
            "xp": prog.xp,
            "level": prog.level,
            "streak_days": prog.streak_days,
        })
