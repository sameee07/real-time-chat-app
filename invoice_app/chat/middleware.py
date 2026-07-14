# from urllib.parse import parse_qs
# from django.contrib.auth.models import AnonymousUser
# from rest_framework_simplejwt.authentication import JWTAuthentication
# from channels.db import database_sync_to_async


# @database_sync_to_async
# def get_user_from_token(token):
#     jwt_auth = JWTAuthentication()
#     validated = jwt_auth.get_validated_token(token)
#     return jwt_auth.get_user(validated)


# class JWTAuthMiddleware:
#     def __init__(self, inner):
#         self.inner = inner

#     async def __call__(self, scope, receive, send):
#         query_string = scope.get("query_string", b"").decode()
#         params = parse_qs(query_string)

#         token_list = params.get("token")

#         if token_list:
#             try:
#                 user = await get_user_from_token(token_list[0])
#                 scope["user"] = user
#             except Exception:
#                 scope["user"] = AnonymousUser()
#         else:
#             scope["user"] = AnonymousUser()

#         return await self.inner(scope, receive, send)
from urllib.parse import parse_qs
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from channels.db import database_sync_to_async


@database_sync_to_async
def get_user_from_token(token):
    jwt_auth = JWTAuthentication()
    validated = jwt_auth.get_validated_token(token)
    return jwt_auth.get_user(validated)


class JWTAuthMiddleware:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        scope["user"] = AnonymousUser()

        # 1️⃣ Try HEADER (Authorization: Bearer <token>)
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization")
        # print("RAW HEADERS:", scope["headers"])

        token = None

        if auth_header:
            try:
                token = auth_header.decode().split(" ")[1]
            except Exception:
                token = None

        # 2️⃣ Fallback to QUERY STRING (?token=...)
        if not token:
            query_string = scope.get("query_string", b"").decode()
            params = parse_qs(query_string)
            token_list = params.get("token")
            if token_list:
                token = token_list[0]

        # 3️⃣ Authenticate
        if token:
            try:
                user = await get_user_from_token(token)
                scope["user"] = user
            except Exception as e:
                print("WS AUTH ERROR:", e)
                scope["user"] = AnonymousUser()

        return await self.inner(scope, receive, send)
