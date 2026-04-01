import base64
import json

import requests
from django.conf import settings
from django.contrib.auth.models import BaseUserManager
from django.utils.encoding import force_str
from .firebase_config import get_firebase_auth
from django.utils.http import urlsafe_base64_decode
from django.utils.translation import gettext_lazy as _
from .utils import discord_get_userinfo, google_oauth_get_userinfo, raise_detailed_error
from firebase_admin import auth

# from .firebase_config import get_firebase_auth
# from .utils import discord_get_userinfo, google_oauth_get_userinfo, raise_detailed_error


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not (email and password):
            raise ValueError("Email address and password is required")
        
        lower_email = email.lower()

        user_data = self.create_user_with_email_and_password(lower_email, password)
        uid = user_data["localId"]

        username = extra_fields.pop('username', email)


        user = self.model(
            email=self.normalize_email(email),
            username=username,
            uid=uid,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user


    def create_user_with_google_oauth(self, access_token):
        """
        Creates and saves a user with given Google OAuth access token
        """
        userinfo = google_oauth_get_userinfo(access_token)
        auth = get_firebase_auth()
        user_record = auth.create_user(email=userinfo["email"])
        
        user = self.model(
            uid=user_record.uid,
            email=userinfo["email"],
            username=userinfo["email"],
            first_name=userinfo.get("given_name", ""),
            last_name=userinfo.get("family_name", ""),
            email_verified=userinfo["email_verified"],
            auth_type="google",
        )
        user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user_with_discord_oauth(self, access_token):
        """
        Creates and saves a user with given Discord OAuth access token
        """
        userinfo = discord_get_userinfo(access_token)
        auth = get_firebase_auth()
        user_record = auth.create_user(email=userinfo["email"])
        
        user = self.model(
            uid=user_record.uid,
            email=userinfo["email"],
            username=userinfo["email"],
            first_name=userinfo["global_name"],
            last_name="",
            email_verified=userinfo["verified"],
            auth_type="discord",
        )
        user.set_unusable_password()
        user.save(using=self._db)
        return user


    def create_superuser(self, email, username, password=None, **extra_fields):
        """
        Creates and saves a Django superuser without going through Firebase.

        This avoids external Firebase configuration requirements when using the
        `createsuperuser` management command.
        """
        if not (email and password):
            raise ValueError("Email address and password is required")

        email = self.normalize_email(email)
        username = username or email

        user = self.model(
            email=email,
            username=username,
            **extra_fields,
        )
        user.set_password(password)
        user.is_admin = True
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user

    def create_user_with_email_and_password(self, email, password):
        """
        Create user in Firebase with email and password
        """
        request_ref = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/signupNewUser?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps({"email": email, "password": password, "returnSecureToken": True})
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        return request_object.json()
    
    def verify_firebase_token(self, id_token):
        """
        Verifies a Firebase ID token and returns the corresponding Django user.
        This can be used for both email/password and Google authentication.
        """
        try:
            # Verify the ID token
            decoded_token = auth.verify_id_token(id_token)
            firebase_uid = decoded_token['uid']

            # Get Django user by Firebase UID
            user = self.model.objects.filter(uid=firebase_uid).first()
            if not user:
                # If user not found by UID, try to find by email
                user = self.model.objects.filter(email=decoded_token['email']).first()
                if user:
                    # Update Firebase UID if found by email
                    user.uid = firebase_uid
                    user.save(using=self._db)
                else:
                    # Create new user if not found
                    user = self.model.objects.create(
                        email=decoded_token['email'],
                        username=decoded_token['email'],
                        uid=firebase_uid,
                        auth_type='email' if 'firebase' in decoded_token.get('sign_in_provider', '') else 'google',
                        email_verified=decoded_token.get('email_verified', False)
                    )

            return decoded_token, user

        except auth.InvalidIdTokenError:
            raise ValueError('Invalid ID token')
        except Exception as e:
            raise ValueError(f'Token verification failed: {str(e)}')

    def get_refresh_token(self, refresh_token):
        """
        Get new access token using refresh token
        """
        request_ref = "https://securetoken.googleapis.com/v1/token?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps(
            {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "returnSecureToken": True,
            }
        )
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        return request_object.json()

    def get_uidb64(self, user):
        """Get base-64 encoded uid"""
        uid_byte = user.uid.encode("ascii")
        uidb64_bytes = base64.b64encode(uid_byte)
        uidb64 = uidb64_bytes.decode("ascii")
        return uidb64

    def get_user_from_uidb64(self, uidb64):
        """Get user from base-64 encoded uid"""
        uid = force_str(urlsafe_base64_decode(uidb64))
        return self.model.objects.get(uid=uid)



    def login_with_email_password(self, email, password):
        """
        Login user with email and password using Firebase
        """
        request_ref = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyPassword?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps({"email": email, "password": password, "returnSecureToken": True})
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        
        firebase_data = request_object.json()
        user = self.model.objects.get(email=email)
        return user, firebase_data

    def login_with_google(self, id_token):
        """
        Login user with Google ID token
        """
        request_ref = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyAssertion?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps({"postBody": f"id_token={id_token}&providerId=google.com", "requestUri": "http://localhost", "returnIdpCredential": True, "sessionId": "123"})
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        
        firebase_data = request_object.json()
        user_info = firebase_data.get("users", [{}])[0]
        email = user_info.get("email")
        
        try:
            user = self.model.objects.get(email=email)
        except self.model.DoesNotExist:
            # Create new user if doesn't exist
            user = self.create_user_with_google_oauth(id_token)
        
        return user, firebase_data

    def update_password(self, user, old_password, new_password):
  
        if user.auth_type != self.model.AUTH_EMAIL:
            raise ValueError("Password update is only available for email authenticated users")

        # Step 1: Re-authenticate with Firebase to get a valid idToken
        try:
            _, firebase_response = self.login_with_email_password(user.email, old_password)
            id_token = firebase_response["idToken"]
        except Exception as e:
            raise ValueError(f"Current password is invalid: {e}")

        # Step 2: Update password in Firebase
        request_ref = f"https://www.googleapis.com/identitytoolkit/v3/relyingparty/setAccountInfo?key={settings.FIREBASE_API_KEY}"
        headers = {"Content-Type": "application/json; charset=UTF-8"}
        data = json.dumps({
            "idToken": id_token,
            "password": new_password,
            "returnSecureToken": True
        })

        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)

        # Step 3: Update password in Django
        user.set_password(new_password)
        user.save()

        # Step 4: Return Firebase tokens to client
        return request_object.json()



    def send_password_reset_email(self, email):
        """
        Send password reset email using Firebase
        """
        request_ref = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/getOobConfirmationCode?key={0}".format(
            settings.FIREBASE_API_KEY
        )
        headers = {"content-type": "application/json; charset=UTF-8"}
        data = json.dumps({"requestType": "PASSWORD_RESET", "email": email})
        request_object = requests.post(request_ref, headers=headers, data=data)
        raise_detailed_error(request_object)
        
        return request_object.json()