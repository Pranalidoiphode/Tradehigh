from django.db import models

# Create your models here.
import json
import base64
import uuid
import requests
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from .manager import UserManager
from django.utils.translation import gettext_lazy as _
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.core.mail import send_mail
from django.conf import settings
from .utils import get_client_ip_address, google_oauth_get_userinfo, discord_get_userinfo, meta_user_profile, raise_detailed_error
from .firebase_config import get_firebase_auth
from django.utils import timezone
from firebase_admin import auth


class User(AbstractUser):
    """
    Custom User model with comprehensive fields
    """
    AUTH_GOOGLE = "google"
    AUTH_EMAIL = "email"
    AUTH_FACEBOOK = "facebook"
    AUTH_DISCORD = "discord"

    AUTH_CHOICES = (
        (AUTH_EMAIL, "email"),
        (AUTH_GOOGLE, "google"),
        (AUTH_FACEBOOK, "facebook"),
        (AUTH_DISCORD, "discord"),
    )

    THEME_CHOICES = [
        ('light', 'Light'),
        ('dark', 'Dark'),
    ]
    
    auth_type = models.CharField(max_length=50, choices=AUTH_CHOICES, default="email")
    uid = models.CharField(max_length=255, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    country = models.CharField(max_length=100, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    country_code = models.CharField(max_length=10, null=True, blank=True)
    contact = models.CharField(max_length=15, null=True, blank=True)
    theme_preference = models.CharField(
        max_length=10,
        choices=THEME_CHOICES,
        default='light',
        help_text=_('User interface theme preference')
    )
    rec_by = models.ForeignKey(
        "User", on_delete=models.PROTECT, null=True, blank=True, related_name="ref_by"
    )
    active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)


    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = UserManager()

    def __str__(self):
        return self.email
    
    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')

    def sign_in_with_custom_token(self):
        # Get custom token
        custom_token = auth.create_custom_token(self.uid)
        custom_token = custom_token.decode("utf-8")

        # Sign In
        request_ref = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps({"token": custom_token, "returnSecureToken": True})
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        self.last_login = timezone.now()
        self.save()
        return request_object.json()

    def reset_password(self, password):
        """
        Reset password without idToken
        """
        request_ref = "https://identitytoolkit.googleapis.com/v1/accounts:update?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        signin_response = self.sign_in_with_custom_token()
        data = json.dumps(
            {
                "returnSecureToken": True,
                "idToken": signin_response["idToken"],
                "password": password,
            }
        )
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        request_object_json = request_object.json()

        self.set_password(password)
        self.save()
        return True