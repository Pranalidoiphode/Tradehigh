from django.contrib import admin

from .models import User
# Register your models here.


@admin.register(User)
class UserModelAdmin(admin.ModelAdmin):
    list_display = [
        "email",
        "first_name",
        "last_name",
        "contact",
        "country",
        "is_active",
    ]
    search_fields = ("email", "country", "contact")

    def has_delete_permission(self, request, obj=None):
        return False

