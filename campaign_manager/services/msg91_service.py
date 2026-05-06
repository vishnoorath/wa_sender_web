"""
MSG91 API client service.
"""

import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class MSG91Service:
    """Service for interacting with MSG91 WhatsApp API."""

    def __init__(self):
        self.endpoint = settings.MSG91_API_ENDPOINT
        self.auth_key = settings.MSG91_AUTH_KEY
        self.integrated_number = settings.MSG91_INTEGRATED_NUMBER

    def build_payload(self, recipient, template_mapping, integrated_number=None):
        """Build the API payload for a single recipient."""
        if integrated_number is None:
            integrated_number = self.integrated_number

        language = recipient.language if hasattr(recipient, 'language') else 'EN'
        template_config = template_mapping.get(language, {})

        template_name = template_config.get('template_name', 'default')
        media_url = template_config.get('media_url', '')
        media_type = template_config.get('media_type', 'image')

        payload = {
            "integrated_number": integrated_number,
            "content_type": "template",
            "payload": {
                "messaging_product": "whatsapp",
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": language, "policy": "deterministic"},
                    "to_and_components": [{
                        "to": [recipient.phone_number],
                        "components": {}
                    }]
                }
            }
        }

        if media_url:
            payload['payload']['template']['to_and_components'][0]['components']['header_1'] = {
                "type": media_type,
                "value": media_url
            }

        return payload

    def send_message(self, payload):
        """Send a WhatsApp message via MSG91 API."""
        if not self.auth_key:
            logger.error("MSG91 Auth Key not configured")
            return {'type': 'error', 'message': 'MSG91 Auth Key not configured'}

        headers = {
            'authkey': self.auth_key,
            'Content-Type': 'application/json'
        }

        try:
            response = requests.post(
                self.endpoint,
                json=payload,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()

            return response.json()

        except requests.exceptions.Timeout:
            logger.error("MSG91 API request timed out")
            return {'type': 'error', 'message': 'Request timed out'}

        except requests.exceptions.RequestException as e:
            logger.error(f"MSG91 API request failed: {str(e)}")
            return {'type': 'error', 'message': str(e)}

    def check_delivery_status(self, message_id):
        """Check the delivery status of a sent message."""
        if not self.auth_key:
            return {'type': 'error', 'message': 'MSG91 Auth Key not configured'}

        status_endpoint = self.endpoint.replace('/bulk/', '/status/')

        headers = {
            'authkey': self.auth_key
        }

        try:
            response = requests.get(
                f"{status_endpoint}{message_id}",
                headers=headers,
                timeout=10
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"MSG91 status check failed: {str(e)}")
            return {'type': 'error', 'message': str(e)}
