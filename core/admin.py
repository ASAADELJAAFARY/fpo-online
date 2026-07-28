from django.contrib import admin
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from .models import VerificationCode
from django.urls import reverse

class SecureAdminMixin:
    """
    Mixin to enforce 2FA verification for admin actions (save/delete).
    Requires a verification code to be verified via session.
    """
    def verify_action_session(self, request):
        if request.session.get('action_verified'):
            # Consume the verification
            del request.session['action_verified']
            return True
        return False

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        if request.method == 'POST' and ('_save' in request.POST or '_addanother' in request.POST or '_continue' in request.POST):
            if not self.verify_action_session(request):
                messages.error(request, "Veuillez vérifier votre identité avec le code envoyé par email avant d'enregistrer.")
                return HttpResponseRedirect(request.path)
        return super().changeform_view(request, object_id, form_url, extra_context)

    def delete_view(self, request, object_id, extra_context=None):
        if request.method == 'POST':
            if not self.verify_action_session(request):
                messages.error(request, "Veuillez vérifier votre identité avec le code envoyé par email avant de supprimer.")
                return HttpResponseRedirect(request.path)
        return super().delete_view(request, object_id, extra_context)

# --- Logic to hide sensitive models from non-superusers ---

class RestrictedAdminMixin:
    """Hide the model from any user who is not a superuser."""
    def has_module_permission(self, request):
        return request.user.is_superuser
    
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_add_permission(self, request):
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

# Re-register User and Group with restrictions
admin.site.unregister(User)
admin.site.unregister(Group)

@admin.register(User)
class SecureUserAdmin(RestrictedAdminMixin, UserAdmin):
    pass

@admin.register(Group)
class SecureGroupAdmin(RestrictedAdminMixin, GroupAdmin):
    pass

@admin.register(VerificationCode)
class VerificationCodeAdmin(RestrictedAdminMixin, admin.ModelAdmin):
    list_display = ('user', 'code', 'purpose', 'created_at', 'is_used')
    list_filter = ('purpose', 'is_used')
    readonly_fields = ('created_at',)
