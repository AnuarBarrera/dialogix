import base64
import os
import logging
from email.mime.text import MIMEText
from typing import Dict, Any, Optional
import json
import requests

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from saas_chatbot.settings import BASE_DIR
from ..domain.ports import ChannelAdapter

logger = logging.getLogger(__name__)

class GmailAdapter(ChannelAdapter):
    """
    Adapter for the Gmail API.
    This adapter is initialized with credentials and does not handle OAuth flows itself.
    """
    SCOPES = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.modify"
    ]

    def __init__(self):
        """
        Initializes the adapter. Credentials are now handled on a per-call basis.
        """
        pass

    @staticmethod
    def _create_credentials_from_config(config: Dict[str, Any]) -> Optional[Credentials]:
        """Creates a Credentials object from a configuration dictionary."""
        if not config:
            logger.error("Cannot create credentials from empty config.")
            return None
        
        try:
            creds = Credentials.from_authorized_user_info(config, GmailAdapter.SCOPES)
            if creds.expired and creds.refresh_token:
                logger.info("Refreshing expired Gmail credentials.")
                creds.refresh(Request())
            return creds
        except Exception as e:
            logger.error(f"Failed to load or refresh Gmail credentials from config: {e}", exc_info=True)
            return None

    @staticmethod
    def _get_client_config_from_env() -> Optional[Dict[str, Any]]:
        """Loads client secret JSON from file or environment variable."""
        # Try to load from file first
        try:
            config_file_path = '/app/google_credentials.json'
            if os.path.exists(config_file_path):
                logger.info(f"Loading Google credentials from file: {config_file_path}")
                with open(config_file_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load Google credentials from file: {e}")

        # Fallback to environment variable
        client_secret_json = os.getenv('GMAIL_CLIENT_SECRET_JSON')
        if not client_secret_json:
            logger.error("CRITICAL: GMAIL_CLIENT_SECRET_JSON environment variable not set and no credentials file found.")
            return None
        try:
            config = json.loads(client_secret_json)
            logger.info(f"Successfully loaded Google credentials from environment variable. Client ID: {config.get('web', {}).get('client_id', 'N/A')[:20]}...")
            logger.info(f"Redirect URIs configured: {config.get('web', {}).get('redirect_uris', [])}")
            return config
        except json.JSONDecodeError as e:
            logger.error(f"CRITICAL: Invalid JSON in GMAIL_CLIENT_SECRET_JSON: {e}")
            return None

    @classmethod
    def create_web_flow(cls, redirect_uri: str):
        """Creates an OAuth 2.0 flow for a web application."""
        logger.info(f"Creating OAuth 2.0 web flow with redirect_uri: {redirect_uri}")
        client_config = cls._get_client_config_from_env()
        if not client_config:
            return None
        
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_config(
            client_config,
            scopes=cls.SCOPES,
            redirect_uri=redirect_uri
        )
        return flow

    @staticmethod
    def get_user_info(credentials: Credentials) -> Optional[Dict[str, Any]]:
        """Gets user profile information from Google."""
        try:
            service = build('oauth2', 'v2', credentials=credentials)
            user_info = service.userinfo().get().execute()
            logger.info(f"Successfully retrieved user info: {user_info.get('email')}")
            return user_info
        except HttpError as e:
            logger.error(f"Failed to get user info: {e}")
            return None

    def send_message(self, recipient: str, message: str, config: Dict[str, Any]) -> Dict[str, Any]:
        credentials = self._create_credentials_from_config(config)
        if not credentials or not credentials.valid:
            logger.error("Cannot send email: Gmail credentials could not be created or are invalid.")
            return {"status": "failed", "provider": "gmail", "error": "Authentication failed."}

        logger.info(f"Attempting to send email via Gmail to: {recipient}")
        
        actual_recipient = config.get('recipient_email', recipient)
        subject = config.get('subject', 'Gracias por contactarnos')
        is_escalation = config.get('is_escalation_notification', False)

        try:
            service = build('gmail', 'v1', credentials=credentials)
            
            profile = service.users().getProfile(userId='me').execute()
            sender_email = profile['emailAddress']
            logger.info(f"Authenticated and sending email as: {sender_email}")

            mime_message = MIMEText(f"""This is a test message body.

Content: {message}""")
            mime_message['to'] = actual_recipient
            mime_message['from'] = sender_email
            mime_message['subject'] = subject
            
            # Agregar cabecera para identificar emails de escalamiento
            if is_escalation:
                mime_message['X-Escalation-Notification'] = 'true'
                logger.info(f"Added X-Escalation-Notification header to email for recipient: {actual_recipient}")
            
            encoded_message = base64.urlsafe_b64encode(mime_message.as_bytes()).decode()
            
            create_message_request = {'raw': encoded_message}
            
            sent_message = service.users().messages().send(userId="me", body=create_message_request).execute()
            
            logger.info(f"Email sent successfully to {actual_recipient}. Message ID: {sent_message['id']}")
            
            return {
                "status": "success",
                "provider": "gmail",
                "message_id": sent_message['id'],
                "recipient": actual_recipient
            }

        except HttpError as error:
            logger.error(f"An HTTP error occurred sending email to {actual_recipient}: {error.content}", exc_info=True)
            return {"status": "failed", "provider": "gmail", "error": f"HTTP Error: {error.resp.status}", "details": str(error.content), "recipient": actual_recipient}
        except Exception as e:
            logger.error(f"An unexpected error occurred sending email to {actual_recipient}: {e}", exc_info=True)
            return {"status": "failed", "provider": "gmail", "error": "An unexpected error occurred.", "details": str(e), "recipient": actual_recipient}

    def get_new_messages(self, start_history_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        credentials = self._create_credentials_from_config(config)
        if not credentials or not credentials.valid:
            logger.error("Cannot get new messages: Gmail credentials could not be created or are invalid.")
            return {"status": "failed", "error": "Authentication failed."}

        logger.info(f"Fetching new messages starting from historyId: {start_history_id}")
        try:
            service = build('gmail', 'v1', credentials=credentials)
            
            messages_added = []
            page_token = None
            
            while True:
                logger.info(f"Querying history.list with startHistoryId={start_history_id} and pageToken={page_token}")
                history_response = service.users().history().list(
                    userId='me',
                    startHistoryId=start_history_id,
                    historyTypes=['messageAdded'],
                    pageToken=page_token
                ).execute()
                
                logger.debug(f"Full history response from Gmail API: {history_response}")

                if 'history' in history_response:
                    for history_record in history_response['history']:
                        if 'messagesAdded' in history_record:
                            for item in history_record['messagesAdded']:
                                # Avoid duplicates if a message appears in multiple history records
                                if item['message'] not in messages_added:
                                    messages_added.append(item['message'])
                
                page_token = history_response.get('nextPageToken')
                if not page_token:
                    logger.info("No more history pages to fetch.")
                    break
                else:
                    logger.info(f"Found nextPageToken, continuing to fetch history.")

            if not messages_added:
                logger.info(f"No new messages found for historyId {start_history_id} after checking all pages.")
                return {"status": "success", "data": []}

            logger.info(f"Found a total of {len(messages_added)} new message(s) across all history pages.")
            message_details = []
            for msg_meta in messages_added:
                msg_id = msg_meta['id']
                try:
                    msg = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
                    
                    payload = msg.get('payload', {})
                    headers = payload.get('headers', [])
                    
                    subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), '')
                    sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), '')
                    recipient = next((h['value'] for h in headers if h['name'].lower() == 'to'), '')
                    escalation_header = next((h['value'] for h in headers if h['name'].lower() == 'x-escalation-notification'), '')
                    
                    body = ""
                    if 'parts' in payload:
                        for part in payload['parts']:
                            if part['mimeType'] == 'text/plain':
                                body_data = part['body'].get('data')
                                if body_data:
                                    body = base64.urlsafe_b64decode(body_data).decode('utf-8')
                                    break
                    elif 'body' in payload and payload['body'].get('data'):
                         body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')

                    message_details.append({
                        "id": msg_id,
                        "from": sender,
                        "to": recipient,
                        "subject": subject,
                        "body": body.strip(),
                        "escalation_header": escalation_header
                    })

                    # Mark the message as read after processing
                    service.users().messages().modify(userId='me', id=msg_id, body={'removeLabelIds': ['UNREAD']}).execute()
                    logger.info(f"Processed and marked message {msg_id} as read.")
                except HttpError as e:
                    # If a single message fails (e.g., deleted in the meantime), log it and continue
                    logger.error(f"Could not fetch or process message {msg_id}. Error: {e}", exc_info=True)
                    continue

            return {"status": "success", "data": message_details}

        except HttpError as error:
            logger.error(f"An HTTP error occurred fetching history: {error.content}", exc_info=True)
            return {"status": "failed", "error": f"HTTP Error: {error.resp.status}", "details": str(error.content)}
        except Exception as e:
            logger.error(f"An unexpected error occurred fetching history: {e}", exc_info=True)
            return {"status": "failed", "error": "An unexpected error occurred.", "details": str(e)}

    def receive_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        logger.warning("receive_message is not implemented for Gmail push. Use Pub/Sub for incoming mail.")
        return {}

    @staticmethod
    def revoke_token(credentials_info: Dict[str, Any]) -> bool:
        """
        Revokes the given OAuth 2.0 token.
        """
        # Use the refresh_token if available, as it's the most important one to revoke.
        token_to_revoke = credentials_info.get('refresh_token') or credentials_info.get('token')

        if not token_to_revoke:
            logger.warning("Cannot revoke token: No refresh_token or token found in credentials.")
            return False

        try:
            response = requests.post('https://oauth2.googleapis.com/revoke',
                params={'token': token_to_revoke},
                headers={'content-type': 'application/x-www-form-urlencoded'})

            if response.status_code == 200:
                logger.info(f"Successfully revoked Gmail token for user associated with email: {credentials_info.get('user_email', 'N/A')}")
                return True
            else:
                # This can happen if the token was already manually revoked, which is not a critical error.
                logger.warning(f"Failed to revoke Gmail token. Status: {response.status_code}, Body: {response.text}")
                return False
        except Exception as e:
            logger.error(f"An unexpected error occurred during token revocation: {e}", exc_info=True)
            return False

    def watch(self, topic_name: str, config: Dict[str, Any]) -> Dict[str, Any]:
        credentials = self._create_credentials_from_config(config)
        if not credentials or not credentials.valid:
            logger.error("Cannot set up watch: Gmail credentials could not be created or are invalid.")
            return {"status": "failed", "error": "Authentication failed."}

        try:
            service = build('gmail', 'v1', credentials=credentials)
            
            request = {
                'labelIds': ['INBOX'],
                'topicName': topic_name
            }
            
            response = service.users().watch(userId='me', body=request).execute()
            logger.info(f"Successfully set up watch on topic '{topic_name}'. Response: {response}")
            return {
                "status": "success",
                "data": response
            }
        except HttpError as error:
            logger.error(f"An HTTP error occurred setting up watch: {error.content}", exc_info=True)
            return {"status": "failed", "error": f"HTTP Error: {error.resp.status}", "details": str(error.content)}
        except Exception as e:
            logger.error(f"An unexpected error occurred setting up watch: {e}", exc_info=True)
            return {"status": "failed", "error": "An unexpected error occurred.", "details": str(e)}

    @staticmethod
    def revoke_token(credentials_info: Dict[str, Any]) -> bool:
        """
        Revokes the given OAuth 2.0 token.
        """
        if not credentials_info.get('token'):
            logger.warning("Cannot revoke token: No token found in credentials.")
            return False

        try:
            # The token to revoke can be an access token or a refresh token.
            # Google's endpoint handles both.
            token_to_revoke = credentials_info.get('refresh_token') or credentials_info.get('token')
            
            response = requests.post('https://oauth2.googleapis.com/revoke',
                params={'token': token_to_revoke},
                headers={'content-type': 'application/x-www-form-urlencoded'})

            if response.status_code == 200:
                logger.info("Successfully revoked Gmail token.")
                return True
            else:
                logger.error(f"Failed to revoke Gmail token. Status: {response.status_code}, Body: {response.text}")
                return False
        except Exception as e:
            logger.error(f"An unexpected error occurred during token revocation: {e}", exc_info=True)
            return False


class WebhookAdapter(ChannelAdapter):
    """
    A generic adapter for a webhook-based channel (e.g., Telegram).
    """
    def send_message(self, recipient: str, message: str, config: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Sending message via WebhookAdapter to {recipient}: '{message[:30]}...'")
        return {"status": "success", "provider": "webhook", "message_id": "simulated-webhook-456"}

    def receive_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Processing incoming webhook in WebhookAdapter.")
        return {
            "tenant_id": payload.get("tenant_id"), # Asume que el tenant_id viene en el payload
            "customer_id": payload.get("user_id", "unknown"),
            "message_content": payload.get("text", ""),
            "channel": "webhook"
        }
