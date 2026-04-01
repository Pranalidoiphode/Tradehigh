import json

import requests
from django.conf import settings
from requests.exceptions import HTTPError

from core.exceptions import FIREBASE_ERRORS, FirebaseError


def google_oauth_get_userinfo(access_token):
    """
    Get user information from Google OAuth access token
    """
    try:
        response = requests.get(
            'https://www.googleapis.com/oauth2/v2/userinfo',
            headers={'Authorization': f'Bearer {access_token}'}
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise ValueError(f"Failed to get Google user info: {str(e)}")


def discord_get_userinfo(access_token):
    """
    Get user information from Discord OAuth access token
    """
    try:
        response = requests.get(
            'https://discord.com/api/users/@me',
            headers={'Authorization': f'Bearer {access_token}'}
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise ValueError(f"Failed to get Discord user info: {str(e)}")


def meta_user_profile(access_token):
    """
    Get user profile from Meta (Facebook) OAuth access token
    """
    try:
        response = requests.get(
            'https://graph.facebook.com/me',
            params={
                'fields': 'id,name,email',
                'access_token': access_token
            }
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise ValueError(f"Failed to get Meta user profile: {str(e)}")


def raise_detailed_error(request_object):
    """
    Raise detailed error from Firebase API response
    """
    try:
        request_object.raise_for_status()
    except requests.exceptions.RequestException as err:
        # if request_object.status_code != 200:
        err_msg = request_object.json()["error"]["message"]
        if err_msg:
            if err_msg in FIREBASE_ERRORS:
                raise FIREBASE_ERRORS[err_msg]
            raise FirebaseError(request_object.json()["error"]["message"])
        raise HTTPError(err)


def google_exchange_code(code, redirect_uri):
    """
    Exchange authorization code for Google OAuth tokens
    """
    try:
        response = requests.post(
            'https://oauth2.googleapis.com/token',
            data={
                'client_id': settings.GOOGLE_CLIENT_ID,
                'client_secret': settings.GOOGLE_CLIENT_SECRET,
                'code': code,
                'grant_type': 'authorization_code',
                'redirect_uri': redirect_uri,
            }
        )
        response.raise_for_status()
        token_data = response.json()
        return token_data.get('access_token'), token_data.get('id_token')
    except requests.RequestException as e:
        raise ValueError(f"Failed to exchange Google code: {str(e)}")


def exchange_code_for_token(code):
    """
    Exchange authorization code for Discord OAuth tokens
    """
    try:
        response = requests.post(
            'https://discord.com/api/oauth2/token',
            data={
                'client_id': settings.DISCORD_CLIENT_ID,
                'client_secret': settings.DISCORD_CLIENT_SECRET,
                'code': code,
                'grant_type': 'authorization_code',
                'redirect_uri': settings.DISCORD_REDIRECT_URI,
            }
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise ValueError(f"Failed to exchange Discord code: {str(e)}")


def get_discord_user_info(access_token):
    """
    Get Discord user information
    """
    try:
        response = requests.get(
            'https://discord.com/api/users/@me',
            headers={'Authorization': f'Bearer {access_token}'}
        )
        response.raise_for_status()
        user_data = response.json()
        return {
            'discord_id': user_data['id'],
            'discord_username': user_data['username'],
            'email': user_data.get('email'),
        }
    except requests.RequestException as e:
        raise ValueError(f"Failed to get Discord user info: {str(e)}")


def get_autherization_url():
    """
    Get Discord authorization URL
    """
    return f"https://discord.com/api/oauth2/authorize?client_id={settings.DISCORD_CLIENT_ID}&redirect_uri={settings.DISCORD_REDIRECT_URI}&response_type=code&scope=identify%20email" 


def get_client_ip_address(request):
    req_headers = request.META
    x_forwarded_for_value = req_headers.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for_value:
        ip_addr = x_forwarded_for_value.split(",")[0].strip()
    else:
        ip_addr = req_headers.get("HTTP_CF_CONNECTING_IP") or req_headers.get("REMOTE_ADDR")
    return ip_addr

def get_ctx(request):
    """
    Get context from request
    """
    return {
        "device_id": request.headers.get("X-Device-Id"),
        "device_name": request.headers.get("X-Device-Name"),
        "browser_id": request.headers.get("X-Browser-Id"),
        "user_agent": request.headers.get("User-Agent"),
        "region": request.headers.get("CF-IPCountry"),
        "ip": get_client_ip_address(request),
        "refresh_token": None,
        "os_name": request.headers.get("X-OS-Name"),
        "app_version": request.headers.get("X-App-Version"),
    }
