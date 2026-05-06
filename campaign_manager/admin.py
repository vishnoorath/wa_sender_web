from django.contrib import admin
from .models import GlobalSettings, Campaign, Recipient, MessageLog


@admin.register(GlobalSettings)
class GlobalSettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'updated_at')
    search_fields = ('key',)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('name', 'status', 'total_recipients', 'success_count', 'failure_count', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name',)


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = ('phone_number', 'language', 'full_name', 'campaign')
    list_filter = ('language', 'campaign')
    search_fields = ('phone_number', 'full_name')


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'status', 'created_at', 'sent_at')
    list_filter = ('status', 'campaign')
