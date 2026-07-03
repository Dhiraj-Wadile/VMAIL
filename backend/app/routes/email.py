from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.auth import get_active_user
from app.core.container import Container, get_container
from app.schemas import ComposeEmail, EmailPreview, VoiceCommand, VoiceResponse

router = APIRouter(prefix="/email", tags=["Email"])


def _services(container: Container = Depends(get_container)):
    return {
        "sender": container.email_sender,
        "fetcher": container.email_fetcher,
        "voice": container.voice_provider,
        "ai": container.ai_service,
    }


class AIComposeRequest(BaseModel):
    recipient: str = Field(..., description="Recipient email or name")
    subject_hint: str = Field(..., description="Subject or subject hint")
    body_hint: str = Field(..., description="Content hint or dictation")
    language: str = Field(default="english", description="Language")
    tone: str = Field(default="professional", description="Email tone")


class AIReplyRequest(BaseModel):
    original_email: str = Field(..., description="Original email content")
    reply_intent: str = Field(..., description="What to reply about")
    tone: str = Field(default="professional", description="Reply tone")


class AISearchRequest(BaseModel):
    query: str = Field(..., description="Natural language search query")
    limit: int = Field(default=20, ge=1, le=50)


class EmailSummarizeRequest(BaseModel):
    body: str = Field(..., description="Email body to summarize")


@router.post("/send")
def compose_email(
    data: ComposeEmail,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    if not data.to or "@" not in data.to:
        raise HTTPException(status_code=400, detail="Invalid recipient email address")
    if not data.subject.strip():
        raise HTTPException(status_code=400, detail="Subject cannot be empty")
    if not data.body.strip():
        raise HTTPException(status_code=400, detail="Body cannot be empty")

    success = services["sender"].send(
        to=data.to,
        subject=data.subject,
        body=data.body,
        attachment_path=data.attachment_path,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send email. Check server logs.")
    return {"message": "Email sent successfully", "to": data.to}


@router.get("/inbox", response_model=list[EmailPreview])
def read_inbox(
    limit: int = Query(10, ge=1, le=50),
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    emails = services["fetcher"].fetch_inbox(limit=limit)
    return [EmailPreview(**e) for e in emails]


@router.get("/summary")
def inbox_summary(
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    return services["fetcher"].get_summary()


@router.delete("/delete/{subject}")
def remove_email(
    subject: str,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    count = services["fetcher"].delete_by_subject(subject)
    return {"message": f"Deleted {count} email(s)", "count": count}


@router.post("/voice-command", response_model=VoiceResponse)
def voice_command(
    data: VoiceCommand,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    if not data.text.strip():
        raise HTTPException(status_code=400, detail="Voice command text is empty")
    if len(data.text) > 500:
        raise HTTPException(status_code=400, detail="Voice command too long")

    voice = services["voice"]
    ai = services["ai"]
    fetcher = services["fetcher"]

    parsed = ai.parse_natural_command(data.text)
    action = parsed["action"]
    confidence = parsed.get("confidence", 0.0)

    if action == "compose":
        recipient = parsed.get("recipient", "")
        if recipient:
            msg = f"Composing email to {recipient}. What is the subject?"
        else:
            msg = "Opening compose mail. Say the recipient, subject, and message."
        voice.speak(msg)
        return VoiceResponse(text=msg, action="navigate", data={"page": "compose", "recipient": recipient})

    elif action == "inbox":
        summary = fetcher.get_summary()
        msg = f"You have {summary['total']} total emails and {summary['unread']} unread."
        voice.speak(msg)
        return VoiceResponse(text=msg, action="speak", data=summary)

    elif action == "delete":
        voice.speak("Please say the subject of the email you want to delete.")
        return VoiceResponse(text="Say the subject to delete", action="ask_subject")

    elif action == "search":
        query = parsed.get("query", "")
        if query:
            emails = fetcher.fetch_inbox(limit=20)
            results = ai.search_emails(query, emails)
            if results:
                count = len(results)
                msg = f"Found {count} email{'s' if count != 1 else ''} matching '{query}'."
                voice.speak(msg)
                return VoiceResponse(text=msg, action="navigate", data={"page": "inbox", "query": query})
            else:
                msg = f"No emails found matching '{query}'."
                voice.speak(msg)
                return VoiceResponse(text=msg, action="speak")
        else:
            voice.speak("What would you like to search for?")
            return VoiceResponse(text="Say what to search for", action="ask_search")

    elif action == "reply":
        voice.speak("Opening your inbox to select an email to reply to.")
        return VoiceResponse(text="Opening inbox for reply", action="navigate", data={"page": "inbox"})

    elif action == "settings":
        voice.speak("Opening settings. You can change language, voice speed, and other preferences.")
        return VoiceResponse(text="Opening settings", action="navigate", data={"page": "dashboard"})

    elif action == "help":
        msg = (
            "You can say: compose mail to write a new email, "
            "check inbox to hear your emails, "
            "delete mail to remove an email, "
            "search followed by keywords to find emails, "
            "reply to respond to an email, "
            "switch to Hindi, Marathi, or English for language change, "
            "or logout to sign out."
        )
        voice.speak(msg)
        return VoiceResponse(text=msg, action="speak")

    elif action == "logout":
        voice.speak("Logging you out now.")
        return VoiceResponse(text="Logging you out", action="logout")

    voice.speak("I did not understand. Say help for available commands.")
    return VoiceResponse(
        text="Command not recognized. Say 'help' for available options.",
        action="unknown",
    )


@router.post("/ai/compose")
def ai_compose(
    data: AIComposeRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    result = ai.compose_email(
        recipient=data.recipient,
        subject_hint=data.subject_hint,
        body_hint=data.body_hint,
        language=data.language,
        tone=data.tone,
    )
    return result


@router.post("/ai/reply")
def ai_reply(
    data: AIReplyRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    reply = ai.generate_reply(
        original_email=data.original_email,
        reply_intent=data.reply_intent,
        tone=data.tone,
    )
    return {"reply": reply}


@router.post("/ai/reply-options")
def ai_reply_options(
    data: AIReplyRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    options = ai.generate_reply_options(original_email=data.original_email)
    return {"options": options}


@router.post("/ai/search")
def ai_search(
    data: AISearchRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    fetcher = services["fetcher"]
    emails = fetcher.fetch_inbox(limit=data.limit)
    results = ai.search_emails(query=data.query, emails=emails)
    return {"results": results[:10], "total": len(results)}


@router.post("/ai/summarize")
def ai_summarize(
    data: EmailSummarizeRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    summary = ai.summarize_email(data.body)
    return {"summary": summary}


@router.post("/ai/parse-command")
def ai_parse_command(
    data: VoiceCommand,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    ai = services["ai"]
    result = ai.parse_natural_command(data.text)
    return result
