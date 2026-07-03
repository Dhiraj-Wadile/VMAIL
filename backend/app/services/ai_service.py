import json
import logging
import re
from typing import Optional

from app.config import settings
from app.core.interfaces import IAIService

logger = logging.getLogger(__name__)


class AIService(IAIService):
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI

                if not settings.OPENAI_API_KEY:
                    logger.warning("OPENAI_API_KEY not configured")
                    return None
                self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except ImportError:
                logger.error("openai package not installed")
                return None
        return self._client

    def compose_email(
        self,
        recipient: str,
        subject_hint: str,
        body_hint: str,
        language: str = "english",
        tone: str = "professional",
    ) -> dict:
        client = self._get_client()
        if client is None:
            return self._fallback_compose(recipient, subject_hint, body_hint)

        try:
            prompt = f"""You are an email composition assistant. Compose a {tone} email.

Recipient: {recipient}
Subject hint: {subject_hint}
Content hint: {body_hint}
Language: {language}

Requirements:
- Make it {tone} but natural
- Fix grammar and improve sentence structure
- Preserve the user's intent
- Keep it concise and clear
- Use proper email format

Return ONLY a JSON object with "subject" and "body" keys, no markdown."""

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an email composition assistant. Always respond with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1000,
            )

            content = response.choices[0].message.content.strip()

            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            result = json.loads(content)
            return {
                "subject": result.get("subject", subject_hint),
                "body": result.get("body", body_hint),
            }

        except Exception as e:
            logger.error(f"AI composition error: {e}")
            return self._fallback_compose(recipient, subject_hint, body_hint)

    def generate_reply(
        self,
        original_email: str,
        reply_intent: str,
        tone: str = "professional",
    ) -> str:
        client = self._get_client()
        if client is None:
            return self._fallback_reply(original_email, reply_intent)

        try:
            prompt = f"""Generate a {tone} reply to this email.

Original email:
{original_email}

Reply intent: {reply_intent}

Requirements:
- Match the {tone} tone
- Be concise and relevant
- Address the key points
- Use proper email conventions"""

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an email reply assistant."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=800,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"AI reply generation error: {e}")
            return self._fallback_reply(original_email, reply_intent)

    def generate_reply_options(
        self,
        original_email: str,
        tones: list[str] = None,
    ) -> dict[str, str]:
        if tones is None:
            tones = ["professional", "friendly", "formal", "short"]

        options = {}
        for tone in tones:
            options[tone] = self.generate_reply(original_email, "Reply appropriately", tone)
        return options

    def summarize_email(self, email_body: str, max_length: int = 100) -> str:
        client = self._get_client()
        if client is None:
            return email_body[:max_length] + "..." if len(email_body) > max_length else email_body

        try:
            prompt = f"""Summarize this email in 1-2 sentences. Be concise.

Email:
{email_body}

Summary:"""

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an email summarizer. Be very concise."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=150,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"AI summarization error: {e}")
            return email_body[:max_length] + "..." if len(email_body) > max_length else email_body

    def search_emails(
        self,
        query: str,
        emails: list[dict],
    ) -> list[dict]:
        query_lower = query.lower()
        scored = []
        for email in emails:
            score = 0
            subject = email.get("subject", "").lower()
            from_addr = email.get("from_addr", "").lower()
            body = email.get("body_preview", "").lower()

            if query_lower in subject:
                score += 10
            if query_lower in from_addr:
                score += 8
            if query_lower in body:
                score += 5

            for word in query_lower.split():
                if word in subject:
                    score += 3
                if word in from_addr:
                    score += 2
                if word in body:
                    score += 1

            if score > 0:
                scored.append((score, email))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored]

    def parse_natural_command(self, text: str) -> dict:
        text_lower = text.lower().strip()

        compose_triggers = [
            "compose", "send", "write", "new mail", "new email", "draft",
            "send email to", "email to", "mail to",
        ]
        for trigger in compose_triggers:
            if trigger in text_lower:
                email_match = re.search(
                    r'[\w.+-]+@[\w-]+\.[\w.]+', text_lower
                )
                if email_match:
                    return {
                        "action": "compose",
                        "recipient": email_match.group(),
                        "confidence": 0.9,
                    }
                return {"action": "compose", "confidence": 0.7}

        inbox_triggers = [
            "inbox", "check mail", "check email", "read mail", "read email",
            "messages", "unread", "latest", "recent",
        ]
        for trigger in inbox_triggers:
            if trigger in text_lower:
                return {"action": "inbox", "confidence": 0.8}

        delete_triggers = ["delete", "remove", "trash", "erase"]
        for trigger in delete_triggers:
            if trigger in text_lower:
                return {"action": "delete", "confidence": 0.7}

        search_triggers = ["search", "find", "look for", "show me"]
        for trigger in search_triggers:
            if trigger in text_lower:
                query = text_lower
                for t in search_triggers:
                    query = query.replace(t, "")
                return {
                    "action": "search",
                    "query": query.strip(),
                    "confidence": 0.8,
                }

        reply_triggers = ["reply", "respond", "answer"]
        for trigger in reply_triggers:
            if trigger in text_lower:
                return {"action": "reply", "confidence": 0.7}

        help_triggers = ["help", "options", "menu", "what can i say", "commands"]
        for trigger in help_triggers:
            if trigger in text_lower:
                return {"action": "help", "confidence": 0.9}

        logout_triggers = ["logout", "exit", "quit", "sign out", "goodbye", "bye"]
        for trigger in logout_triggers:
            if trigger in text_lower:
                return {"action": "logout", "confidence": 0.9}

        settings_triggers = ["settings", "preferences", "config", "language"]
        for trigger in settings_triggers:
            if trigger in text_lower:
                return {"action": "settings", "confidence": 0.7}

        return {"action": "unknown", "confidence": 0.0}

    def _fallback_compose(self, recipient: str, subject: str, body: str) -> dict:
        return {
            "subject": subject,
            "body": body,
        }

    def _fallback_reply(self, original: str, intent: str) -> str:
        return f"Thank you for your email. I will get back to you soon.\n\nBest regards"
