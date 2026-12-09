from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


class CustomUserAdmin(UserAdmin):
    model = CustomUser
    fieldsets = UserAdmin.fieldsets + (('Role', {'fields': ('role',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Role', {'fields': ('role',)}),)
    list_display = ['username', 'email', 'role', 'is_staff']
    list_filter = ['role', 'is_staff']


admin.site.register(CustomUser, CustomUserAdmin)
