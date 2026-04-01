
from rest_framework.exceptions import APIException


class InvalidAuthToken(APIException):
    status_code = 401
    default_detail = "invalid-auth-tkn-given"
    default_code = "invalid_token"


class FirebaseError(APIException):
    status_code = 400
    default_detail = "not-valid-fb-user"
    default_code = "no_firebase_uid"


class EmailAlreadyExist(APIException):
    status_code = 400
    default_detail = "email-exists"
    default_code = "email_exists"


class UserNotFound(APIException):
    status_code = 404
    default_detail = "user-not-found"
    default_code = "user_not_found"


FIREBASE_ERRORS = {
    "EMAIL_EXISTS": EmailAlreadyExist,
    "TOKEN_EXPIRED": InvalidAuthToken,
    "USER_NOT_FOUND": UserNotFound,
    # "FIREBASE_ERROR": FirebaseError,
}