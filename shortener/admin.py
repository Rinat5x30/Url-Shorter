from django.contrib import admin

from .models import Link


@admin.register(Link)
class LinkAdmin(admin.ModelAdmin):
    list_display = ["code", "original_url", "clicks", "created_at"]
    search_fields = ["code", "original_url"]
    readonly_fields = ["clicks", "created_at"]
