"""
Views for Campaign Manager web interface.
"""

import csv
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect

from .models import Campaign, Recipient, MessageLog, GlobalSettings
from .services.csv_service import CSVService
from .tasks import process_campaign


def health_check(request):
    """Health check endpoint for Docker."""
    return JsonResponse({'status': 'ok'})


def dashboard(request):
    """Main dashboard view."""
    campaigns = Campaign.objects.all()[:10]
    total_campaigns = Campaign.objects.count()
    active_campaigns = Campaign.objects.filter(status='running').count()
    completed_campaigns = Campaign.objects.filter(status='completed').count()

    auth_key = GlobalSettings.objects.filter(key='MSG91_AUTH_KEY').first()

    context = {
        'campaigns': campaigns,
        'total_campaigns': total_campaigns,
        'active_campaigns': active_campaigns,
        'completed_campaigns': completed_campaigns,
        'has_auth_key': bool(auth_key and auth_key.value),
    }
    return render(request, 'campaign_manager/dashboard.html', context)


@csrf_protect
@require_http_methods(["GET", "POST"])
def settings_view(request):
    """Global settings view."""
    if request.method == 'POST':
        auth_key = request.POST.get('auth_key', '').strip()
        integrated_number = request.POST.get('integrated_number', '').strip()

        setting, _ = GlobalSettings.objects.get_or_create(key='MSG91_AUTH_KEY')
        setting.value = auth_key
        setting.save()

        setting, _ = GlobalSettings.objects.get_or_create(key='MSG91_INTEGRATED_NUMBER')
        setting.value = integrated_number
        setting.save()

        messages.success(request, 'Settings saved successfully.')
        return redirect('campaign_manager:settings')

    settings_obj = GlobalSettings.objects.filter(key__in=['MSG91_AUTH_KEY', 'MSG91_INTEGRATED_NUMBER'])
    settings_dict = {s.key: s.value for s in settings_obj}

    context = {
        'auth_key': settings_dict.get('MSG91_AUTH_KEY', ''),
        'integrated_number': settings_dict.get('MSG91_INTEGRATED_NUMBER', '919326632361'),
    }
    return render(request, 'campaign_manager/settings.html', context)


def save_settings(request):
    """API endpoint to save settings."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            auth_key = data.get('auth_key', '')
            integrated_number = data.get('integrated_number', '919326632361')

            setting, _ = GlobalSettings.objects.get_or_create(key='MSG91_AUTH_KEY')
            setting.value = auth_key
            setting.save()

            setting, _ = GlobalSettings.objects.get_or_create(key='MSG91_INTEGRATED_NUMBER')
            setting.value = integrated_number
            setting.save()

            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)


def campaign_list(request):
    """List all campaigns."""
    campaigns = Campaign.objects.all().order_by('-created_at')
    return render(request, 'campaign_manager/campaign_list.html', {'campaigns': campaigns})


@csrf_protect
@require_http_methods(["GET", "POST"])
def campaign_create(request):
    """Create a new campaign."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, 'Campaign name is required.')
            return redirect('campaign_manager:campaign_list')

        campaign = Campaign.objects.create(name=name, status='draft')
        messages.success(request, f'Campaign "{name}" created successfully.')
        return redirect('campaign_manager:campaign_upload_csv', campaign_id=campaign.id)

    return render(request, 'campaign_manager/campaign_create.html')


def campaign_detail(request, campaign_id):
    """View campaign details."""
    campaign = get_object_or_404(Campaign, id=campaign_id)
    recipients = campaign.recipients.all()[:50]
    recent_logs = campaign.message_logs.all()[:20]

    context = {
        'campaign': campaign,
        'recipients': recipients,
        'recent_logs': recent_logs,
    }
    return render(request, 'campaign_manager/campaign_detail.html', context)


@csrf_protect
@require_http_methods(["GET", "POST"])
def campaign_edit(request, campaign_id):
    """Edit campaign configuration - name, CSV file, and column mapping."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status not in ['draft', 'ready', 'failed']:
        messages.warning(request, 'Campaign cannot be modified while running.')
        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    csv_service = None
    headers = []
    if campaign.csv_file:
        csv_service = CSVService(campaign.csv_file)
        csv_service.parse()
        headers = csv_service.headers

    if request.method == 'POST':
        action = request.POST.get('action', 'name')

        if action == 'name':
            name = request.POST.get('name', '').strip()
            if name:
                campaign.name = name
                campaign.save()
            messages.success(request, 'Campaign name updated.')

        elif action == 'csv':
            csv_file = request.FILES.get('csv_file')
            if csv_file:
                campaign.csv_file = csv_file
                campaign.column_mapping = {}
                campaign.template_mapping = {}
                campaign.save()
                messages.success(request, 'CSV file updated. Please re-map columns.')
                return redirect('campaign_manager:campaign_map_columns', campaign_id=campaign.id)

        elif action == 'mapping':
            phone_column = request.POST.get('phone_column')
            language_column = request.POST.get('language_column', '') or None
            name_column = request.POST.get('name_column', '') or None

            if not phone_column:
                messages.error(request, 'Phone number column is required.')
            else:
                campaign.column_mapping = {
                    'phone_number': phone_column,
                    'language': language_column,
                    'name': name_column,
                }
                campaign.template_mapping = {}
                campaign.save()
                messages.success(request, 'Column mapping updated. Please re-configure templates.')
                return redirect('campaign_manager:campaign_template_mapping', campaign_id=campaign.id)

        elif action == 'templates':
            csv_service = CSVService(campaign.csv_file)
            csv_service.parse()
            language_column = campaign.column_mapping.get('language')
            languages_in_csv = csv_service.get_languages_in_csv(language_column) if language_column else ['EN']

            template_mapping = {}
            for lang in languages_in_csv:
                template_name = request.POST.get(f'template_name_{lang}', '')
                media_url = request.POST.get(f'media_url_{lang}', '')
                media_type = request.POST.get(f'media_type_{lang}', 'image')
                template_mapping[lang] = {
                    'template_name': template_name,
                    'media_url': media_url,
                    'media_type': media_type,
                }

            campaign.template_mapping = template_mapping
            campaign.save()
            messages.success(request, 'Template mapping updated.')

            Recipient.objects.filter(campaign=campaign).delete()
            for recipient_data in csv_service.validate_recipients(
                phone_column=campaign.column_mapping.get('phone_number'),
                language_column=language_column,
                name_column=campaign.column_mapping.get('name')
            )['valid']:
                Recipient.objects.create(campaign=campaign, **recipient_data)

            campaign.total_recipients = campaign.recipients.count()
            campaign.status = 'ready'
            campaign.save()
            messages.success(request, f'Campaign updated with {campaign.total_recipients} recipients.')

        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    context = {
        'campaign': campaign,
        'headers': headers,
        'languages': list(campaign.template_mapping.keys()) if campaign.template_mapping else [],
    }
    return render(request, 'campaign_manager/campaign_edit.html', context)


@csrf_protect
@require_http_methods(["POST"])
def campaign_delete(request, campaign_id):
    """Delete a campaign."""
    campaign = get_object_or_404(Campaign, id=campaign_id)
    name = campaign.name
    campaign.delete()
    messages.success(request, f'Campaign "{name}" deleted.')
    return redirect('campaign_manager:campaign_list')


def campaign_upload_csv(request, campaign_id):
    """Step 1: Upload CSV file for campaign."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status not in ['draft']:
        messages.warning(request, 'Campaign cannot be modified.')
        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        campaign.csv_file = csv_file
        campaign.save()

        messages.success(request, 'CSV file uploaded. Please map the columns.')
        return redirect('campaign_manager:campaign_map_columns', campaign_id=campaign.id)

    return render(request, 'campaign_manager/campaign_upload.html', {'campaign': campaign})


def campaign_map_columns(request, campaign_id):
    """Step 2: Map CSV columns to required fields."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status not in ['draft']:
        messages.warning(request, 'Campaign cannot be modified.')
        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    if not campaign.csv_file:
        messages.warning(request, 'Please upload a CSV file first.')
        return redirect('campaign_manager:campaign_upload_csv', campaign_id=campaign.id)

    csv_service = CSVService(campaign.csv_file)
    df = csv_service.parse()

    if df is None:
        messages.error(request, 'Failed to parse CSV file.')
        return redirect('campaign_manager:campaign_upload_csv', campaign_id=campaign.id)

    headers = csv_service.headers

    if request.method == 'POST':
        phone_column = request.POST.get('phone_column')
        language_column = request.POST.get('language_column', '')
        name_column = request.POST.get('name_column', '')

        if not phone_column:
            messages.error(request, 'Phone number column is required.')
            return render(request, 'campaign_manager/campaign_map.html', {
                'campaign': campaign,
                'headers': headers,
            })

        column_mapping = {
            'phone_number': phone_column,
            'language': language_column if language_column else None,
            'name': name_column if name_column else None,
        }
        campaign.column_mapping = column_mapping
        campaign.save()

        messages.success(request, 'Columns mapped successfully.')
        return redirect('campaign_manager:campaign_template_mapping', campaign_id=campaign.id)

    context = {
        'campaign': campaign,
        'headers': headers,
    }
    return render(request, 'campaign_manager/campaign_map.html', context)


def campaign_template_mapping(request, campaign_id):
    """Step 3: Map language codes to MSG91 templates."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status not in ['draft']:
        messages.warning(request, 'Campaign cannot be modified.')
        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    if not campaign.csv_file or not campaign.column_mapping:
        messages.warning(request, 'Please complete previous steps first.')
        return redirect('campaign_manager:campaign_upload_csv', campaign_id=campaign.id)

    csv_service = CSVService(campaign.csv_file)
    csv_service.parse()

    language_column = campaign.column_mapping.get('language')
    languages_in_csv = csv_service.get_languages_in_csv(language_column) if language_column else ['EN']

    if request.method == 'POST':
        template_mapping = {}

        for lang in languages_in_csv:
            template_name = request.POST.get(f'template_name_{lang}', '')
            media_url = request.POST.get(f'media_url_{lang}', '')
            media_type = request.POST.get(f'media_type_{lang}', 'image')

            template_mapping[lang] = {
                'template_name': template_name,
                'media_url': media_url,
                'media_type': media_type,
            }

        campaign.template_mapping = template_mapping
        campaign.save()

        csv_service.validate_recipients(
            phone_column=campaign.column_mapping.get('phone_number'),
            language_column=language_column,
            name_column=campaign.column_mapping.get('name')
        )

        Recipient.objects.filter(campaign=campaign).delete()

        for recipient_data in csv_service.validate_recipients(
            phone_column=campaign.column_mapping.get('phone_number'),
            language_column=language_column,
            name_column=campaign.column_mapping.get('name')
        )['valid']:
            Recipient.objects.create(campaign=campaign, **recipient_data)

        campaign.total_recipients = campaign.recipients.count()
        campaign.status = 'ready'
        campaign.save()

        messages.success(request, f'Campaign ready with {campaign.total_recipients} recipients.')
        return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)

    context = {
        'campaign': campaign,
        'languages': languages_in_csv,
    }
    return render(request, 'campaign_manager/campaign_template_mapping.html', context)


@csrf_protect
@require_http_methods(["POST"])
def campaign_start(request, campaign_id):
    """Start a campaign."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status != 'ready':
        return JsonResponse({'success': False, 'error': 'Campaign is not ready'}, status=400)

    process_campaign.delay(campaign_id)

    return JsonResponse({'success': True, 'message': 'Campaign started'})


@csrf_protect
@require_http_methods(["POST"])
def campaign_stop(request, campaign_id):
    """Stop a running campaign."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status != 'running':
        return JsonResponse({'success': False, 'error': 'Campaign is not running'}, status=400)

    campaign.status = 'cancelled'
    campaign.save()

    return JsonResponse({'success': True, 'message': 'Campaign stopped'})


def campaign_export_logs(request, campaign_id):
    """Export campaign logs as CSV."""
    campaign = get_object_or_404(Campaign, id=campaign_id)
    logs = campaign.message_logs.select_related('recipient').all()

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="message_log_{campaign_id}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Phone', 'Language', 'Name', 'Status', 'Error', 'Sent At', 'Delivered At'])

    for log in logs:
        writer.writerow([
            log.recipient.phone_number,
            log.recipient.language,
            log.recipient.full_name,
            log.status,
            log.error_message,
            log.sent_at or '',
            log.delivered_at or '',
        ])

    return response


def campaign_status_api(request, campaign_id):
    """API endpoint for campaign status."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    return JsonResponse({
        'id': campaign.id,
        'name': campaign.name,
        'status': campaign.status,
        'total': campaign.total_recipients,
        'processed': campaign.processed_count,
        'success': campaign.success_count,
        'failure': campaign.failure_count,
        'progress': (campaign.processed_count / campaign.total_recipients * 100) if campaign.total_recipients > 0 else 0,
    })


@csrf_protect
@require_http_methods(["POST"])
def campaign_reset(request, campaign_id):
    """Reset campaign to draft status to allow reconfiguration."""
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if campaign.status not in ['ready', 'failed', 'completed', 'cancelled']:
        return JsonResponse({'success': False, 'error': 'Campaign cannot be reset'}, status=400)

    campaign.status = 'draft'
    campaign.processed_count = 0
    campaign.success_count = 0
    campaign.failure_count = 0
    campaign.started_at = None
    campaign.completed_at = None
    campaign.save()

    return redirect('campaign_manager:campaign_detail', campaign_id=campaign.id)
