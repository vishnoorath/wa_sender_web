"""
SQL Schemas for Campaign Manager
"""

from django.db import models
from django.utils import timezone


class GlobalSettings(models.Model):
    """Global application settings stored as key-value pairs."""
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'global_settings'
        verbose_name = 'Global Setting'
        verbose_name_plural = 'Global Settings'

    def __str__(self):
        return self.key


class Campaign(models.Model):
    """WhatsApp campaign model."""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('ready', 'Ready'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]

    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    csv_file = models.FileField(upload_to='uploads/csv/')
    column_mapping = models.JSONField(default=dict, blank=True)
    template_mapping = models.JSONField(default=dict, blank=True)

    total_recipients = models.IntegerField(default=0)
    processed_count = models.IntegerField(default=0)
    success_count = models.IntegerField(default=0)
    failure_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'campaigns'
        ordering = ['-created_at']
        verbose_name = 'Campaign'
        verbose_name_plural = 'Campaigns'

    def __str__(self):
        return self.name

    def start(self):
        self.status = 'running'
        self.started_at = timezone.now()
        self.save()

    def complete(self):
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()

    def fail(self):
        self.status = 'failed'
        self.completed_at = timezone.now()
        self.save()


class Recipient(models.Model):
    """Recipient model for campaign recipients."""
    LANGUAGE_CHOICES = [
        ('AS', 'Assamese'),
        ('BN', 'Bengali'),
        ('EN', 'English'),
        ('GU', 'Gujarati'),
        ('HI', 'Hindi'),
        ('KA', 'Kannada'),
        ('ML', 'Malayalam'),
        ('MR', 'Marathi'),
        ('OR', 'Odia'),
        ('PA', 'Punjabi'),
        ('TA', 'Tamil'),
        ('TE', 'Telugu'),
        ('UR', 'Urdu'),
    ]

    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='recipients')
    phone_number = models.CharField(max_length=15)
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='EN')
    full_name = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'recipients'
        ordering = ['id']
        verbose_name = 'Recipient'
        verbose_name_plural = 'Recipients'

    def __str__(self):
        return f"{self.phone_number} ({self.language})"


class MessageLog(models.Model):
    """Audit log for all message sends."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('read', 'Read'),
        ('failed', 'Failed'),
    ]

    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='message_logs')
    recipient = models.ForeignKey(Recipient, on_delete=models.CASCADE, related_name='message_logs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    api_request = models.JSONField(default=dict, blank=True)
    api_response = models.JSONField(default=dict, blank=True)

    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'message_logs'
        ordering = ['-created_at']
        verbose_name = 'Message Log'
        verbose_name_plural = 'Message Logs'

    def __str__(self):
        return f"{self.recipient.phone_number} - {self.status}"
