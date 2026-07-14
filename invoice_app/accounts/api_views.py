# # accounts/api_views.py

# from django.contrib.auth import authenticate, login, logout
# from django.http import JsonResponse
# from django.views.decorators.csrf import csrf_exempt
# from django.contrib.auth.decorators import login_required
# import json


# @csrf_exempt
# def login_api(request):
#     if request.method != "POST":
#         return JsonResponse({"error": "POST required"}, status=405)

#     try:
#         data = json.loads(request.body.decode("utf-8"))
#     except json.JSONDecodeError:
#         return JsonResponse(
#             {"error": "Invalid or empty JSON body"},
#             status=400
#         )

#     username = data.get("username")
#     password = data.get("password")
#     # print(username , password)
#     if not username or not password:
#         return JsonResponse(
#             {"error": "username and password required"},
#             status=400
#         )

#     user = authenticate(username=username, password=password)

#     if user is None:
#         return JsonResponse(
#             {"error": "Invalid Username or Password"},
#             status=401
#         )

#     login(request, user)

#     return JsonResponse({
#         "id": user.id,
#         "username": user.username
#     })


# @csrf_exempt
# def logout_api(request):
#     """
#     React Logout API
#     """
#     logout(request)
#     return JsonResponse({"success": True})


# @login_required
# def me_api(request):
#     """
#     Get current logged-in user
#     """
#     user = request.user
#     return JsonResponse({
#         "id": user.id,
#         "username": user.username
#     })

from django.contrib.auth import authenticate
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from .serializers import RegisterSerializer

@api_view(["POST"])
@permission_classes([AllowAny])
def login_api(request):
    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        return Response(
            {"error": "username and password required"},
            status=400
        )

    user = authenticate(username=username, password=password)
    if not user:
        return Response(
            {"error": "Invalid username or password"},
            status=401
        )

    refresh = RefreshToken.for_user(user)

    return Response({
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": {
            "id": user.id,
            "username": user.username
        }
    })
@api_view(["POST"])
@permission_classes([AllowAny])

def registerAPI(request):
    serializer =RegisterSerializer(data=request.data)
    print(serializer)
    if serializer.is_valid():
        serializer.save()
        return Response({
            "message":"registered successfully "
        } , status=status.HTTP_201_CREATED)
    return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)

@api_view(["POST"])
@permission_classes([AllowAny])
def logout_api(request):
    # JWT logout is frontend-side (delete token)
    return Response({"message": "Logout successful"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_api(request):
    user = request.user
    return Response({
        "id": user.id,
        "username": user.username
    })
