import firebase_admin
from firebase_admin import auth, credentials
from django.conf import settings
import json


def initialize_firebase():
    """
    Initialize Firebase Admin SDK
    """
    try:

        firebase_admin.get_app()
    except ValueError:

        if settings.FIREBASE_PRIVATE_KEY:
            cred_dict = {
                "type": "service_account",
                "project_id": settings.FIREBASE_PROJECT_ID,
                "private_key_id": settings.FIREBASE_PRIVATE_KEY_ID,
                "private_key": settings.FIREBASE_PRIVATE_KEY.replace('\\n', '\n'),
                "client_email": settings.FIREBASE_CLIENT_EMAIL,
                "client_id": settings.FIREBASE_CLIENT_ID,
                "auth_uri": settings.FIREBASE_AUTH_URI,
                "token_uri": settings.FIREBASE_TOKEN_URI,
                "auth_provider_x509_cert_url": settings.FIREBASE_AUTH_PROVIDER_X509_CERT_URL,
                "client_x509_cert_url": settings.FIREBASE_CLIENT_X509_CERT_URL
            }
            cred = credentials.Certificate(cred_dict)
        else:

            cred = credentials.Certificate('clario-ai-firebase-admin-sdk.json')
        
        firebase_admin.initialize_app(cred)


def get_firebase_auth():
  
    initialize_firebase()
    return auth 