import imaplib
import email
import logging
import re
from email.message import Message
from typing import Optional

from app.config import settings
from app.core.interfaces import IEmailFetcher

logger = logging.getLogger(__name__)


class ImapClient(IEmailFetcher):
    def __init__(self):
        self._mail: Optional[imaplib.IMAP4_SSL] = None

    def _connect(self) -> imaplib.IMAP4_SSL:
        mail = imaplib.IMAP4_SSL(settings.IMAP_SERVER, settings.IMAP_PORT)
        mail.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        mail.select("INBOX")
        self._mail = mail
        return mail

    def _disconnect(self) -> None:
        if self._mail:
            try:
                self._mail.logout()
            except Exception:
                pass
            self._mail = None

    def fetch_inbox(self, limit: int = 10) -> list[dict]:
        try:
            mail = self._connect()
            status, raw_ids = mail.search(None, "ALL")
            if status != "OK" or not raw_ids or not raw_ids[0]:
                self._disconnect()
                return []

            all_ids = raw_ids[0].split()
            latest_ids = all_ids[-limit:] if len(all_ids) >= limit else all_ids

            emails = []
            for num in reversed(latest_ids):
                try:
                    status, data = mail.fetch(num, "(RFC822)")
                    if status != "OK" or not data or not data[0]:
                        continue
                    raw_msg = data[0][1]
                    if isinstance(raw_msg, bytes):
                        msg = email.message_from_bytes(raw_msg)
                    else:
                        msg = email.message_from_string(raw_msg.decode("utf-8", errors="ignore"))

                    emails.append(self._parse_email(num.decode(), msg))
                except Exception as e:
                    logger.warning(f"Failed to fetch email {num}: {e}")
                    continue

            self._disconnect()
            return emails

        except imaplib.IMAP4.error as e:
            logger.error(f"IMAP connection error: {e}")
            return []
        except Exception as e:
            logger.error(f"Failed to fetch inbox: {e}")
            return []

    def get_summary(self) -> dict:
        try:
            mail = self._connect()
            _, all_mails = mail.search(None, "ALL")
            total = len(all_mails[0].split()) if all_mails[0] else 0
            _, unseen = mail.search(None, "UNSEEN")
            unread = len(unseen[0].split()) if unseen[0] else 0
            self._disconnect()
            return {"total": total, "unread": unread}
        except Exception as e:
            logger.error(f"Failed to get summary: {e}")
            return {"total": 0, "unread": 0}

    def delete_by_subject(self, subject_filter: str) -> int:
        safe_filter = self._sanitize_search(subject_filter)
        try:
            mail = self._connect()
            status, raw_ids = mail.search(None, f'SUBJECT "{safe_filter}"')
            if status != "OK" or not raw_ids or not raw_ids[0]:
                self._disconnect()
                return 0

            ids = raw_ids[0].split()
            for mid in ids:
                mail.store(mid, "+FLAGS", "\\Deleted")
            mail.expunge()
            self._disconnect()
            logger.info(f"Deleted {len(ids)} email(s) with subject: {subject_filter}")
            return len(ids)
        except Exception as e:
            logger.error(f"Failed to delete emails: {e}")
            return 0

    @staticmethod
    def _sanitize_search(value: str) -> str:
        """Remove IMAP control characters to prevent injection."""
        return re.sub(r'[\\"(){}[\]]', "", value)[:200]

    @staticmethod
    def _parse_email(msg_id: str, msg: Message) -> dict:
        body_text = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body_text = payload.decode("utf-8", errors="ignore")[:300]
                    break
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                body_text = payload.decode("utf-8", errors="ignore")[:300]

        return {
            "id": msg_id,
            "from_addr": msg["From"] or "(Unknown)",
            "subject": msg["Subject"] or "(No Subject)",
            "body_preview": body_text,
            "date": msg["Date"],
        }
