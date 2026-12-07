from django.contrib import admin
from .models import SavedEvent


@admin.register(SavedEvent)
class SavedEventAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'date', 'status', 'tickets_wanted', 'created_at')
    list_filter = ('status', 'city')
    search_fields = ('name', 'venue_name', 'city', 'note')
