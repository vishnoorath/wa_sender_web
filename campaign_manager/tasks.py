"""
Background task execution logic for campaigns.
"""

import time
import logging
from celery import shared_task
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_campaign(self, campaign_id):
    """Process a campaign: send messages to all recipients."""
    from .models import Campaign, MessageLog

    try:
        campaign = Campaign.objects.get(id=campaign_id)
    except Campaign.DoesNotExist:
        logger.error(f"Campaign {campaign_id} not found")
        return {'error': 'Campaign not found'}

    if campaign.status not in ['ready', 'running']:
        logger.warning(f"Campaign {campaign_id} is not in a runnable state: {campaign.status}")
        return {'error': f'Campaign status is {campaign.status}'}

    campaign.start()

    try:
        from .services.msg91_service import MSG91Service

        msg91_service = MSG91Service()

        recipients = campaign.recipients.all()
        total = recipients.count()

        for index, recipient in enumerate(recipients):
            try:
                msg_log = MessageLog.objects.create(
                    campaign=campaign,
                    recipient=recipient,
                    status='pending'
                )

                payload = msg91_service.build_payload(
                    recipient=recipient,
                    template_mapping=campaign.template_mapping,
                    integrated_number=settings.MSG91_INTEGRATED_NUMBER
                )

                msg_log.api_request = payload
                msg_log.save()

                response = msg91_service.send_message(payload)

                msg_log.api_response = response
                msg_log.sent_at = timezone.now()

                if response.get('type') == 'success':
                    msg_log.status = 'sent'
                    campaign.success_count += 1
                else:
                    msg_log.status = 'failed'
                    msg_log.error_message = response.get('message', 'Unknown error')
                    campaign.failure_count += 1

                msg_log.save()

            except Exception as e:
                logger.error(f"Error processing recipient {recipient.id}: {str(e)}")
                msg_log.status = 'failed'
                msg_log.error_message = str(e)
                msg_log.save()
                campaign.failure_count += 1

            campaign.processed_count = index + 1
            campaign.save()

            if settings.CAMPAIGN_RATE_LIMIT_DELAY > 0:
                time.sleep(settings.CAMPAIGN_RATE_LIMIT_DELAY)

        campaign.complete()

        return {
            'campaign_id': campaign_id,
            'total': total,
            'success': campaign.success_count,
            'failure': campaign.failure_count
        }

    except Exception as e:
        logger.error(f"Campaign {campaign_id} failed: {str(e)}")
        campaign.fail()
        raise self.retry(exc=e, countdown=60)


@shared_task
def check_msg91_delivery(message_log_id):
    """Check delivery status for a specific message."""
    from .models import MessageLog
    from .services.msg91_service import MSG91Service

    try:
        msg_log = MessageLog.objects.get(id=message_log_id)
    except MessageLog.DoesNotExist:
        return {'error': 'MessageLog not found'}

    msg91_service = MSG91Service()
    response = msg91_service.check_delivery_status(msg_log.api_response.get('message_id'))

    if response.get('status'):
        msg_log.status = response['status'].lower()
        if response['status'].lower() == 'delivered':
            msg_log.delivered_at = timezone.now()
        msg_log.save()

    return response
