from django.contrib import admin
from .models import Event
from core.admin import SecureAdminMixin


@admin.register(Event)
class EventAdmin(SecureAdminMixin, admin.ModelAdmin):
    list_display = ('title', 'level', 'event_type', 'date', 'is_past')
    list_filter = ('level', 'event_type')
    search_fields = ('title', 'description')
    date_hierarchy = 'date'

    def is_past(self, obj):
        return obj.is_past()
    is_past.boolean = True
    is_past.short_description = 'Terminé'
