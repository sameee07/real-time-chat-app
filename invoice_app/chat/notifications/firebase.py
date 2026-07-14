import firebase_admin
from firebase_admin import credentials, messaging
from django.conf import settings

_firebase_app = None


def get_firebase_app():
    global _firebase_app

    if _firebase_app is None:
        cred = credentials.Certificate(
            settings.FIREBASE_CREDENTIALS_PATH
        )
        _firebase_app = firebase_admin.initialize_app(cred)

    return _firebase_app


def send_push(
    *,
    token: str,
    title: str,
    body: str,
    data: dict | None = None,
):
    get_firebase_app()
    payload=data or {}
    payload['title']=title
    payload['body']=body
    message=messaging.Message(
        token=token,
        data=payload,
    )


    # message = messaging.Message(
    #     token=token,
    #     notification=messaging.Notification(
    #         title=title,
    #         body=body,
    #     ),
    #     data=data or {},
    # )

    return messaging.send(message)
