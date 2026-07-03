import logging
import smtplib
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from pathlib import Path
from typing import Optional

from app.config import settings
from app.core.interfaces import IEmailSender

logger = logging.getLogger(__name__)


class SmtpClient(IEmailSender):
    def send(
        self,
        to: str,
        subject: str,
        body: str,
        attachment_path: Optional[str] = None,
    ) -> bool:
        try:
            return self._send_with_smtp(to, subject, body, attachment_path)
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP authentication failed. Check SMTP_USERNAME and SMTP_PASSWORD.")
            return False
        except smtplib.SMTPRecipientsRefused:
            logger.error(f"Recipient refused: {to}")
            return False
        except smtplib.SMTPServerDisconnected:
            logger.error("SMTP server disconnected unexpectedly")
            return False
        except Exception as e:
            logger.error(f"SMTP send error: {e}")
            return False

    def _send_with_smtp(
        self,
        to: str,
        subject: str,
        body: str,
        attachment_path: Optional[str],
    ) -> bool:
        msg = MIMEMultipart()
        msg["From"] = settings.SMTP_USERNAME
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        if attachment_path:
            path = Path(attachment_path)
            if not path.exists():
                logger.warning(f"Attachment not found: {attachment_path}")
            elif not path.is_file():
                logger.warning(f"Attachment path is not a file: {attachment_path}")
            else:
                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f"attachment; filename={path.name}")
                    msg.attach(part)

        server = smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT)
        if settings.SMTP_USE_TLS:
            server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.sendmail(settings.SMTP_USERNAME, to, msg.as_string())
        server.quit()

        logger.info(f"Email sent to {to}")
        return True
