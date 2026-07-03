import os
import urllib.request
import json
from dotenv import load_dotenv

load_dotenv()

BASE = os.getenv("TEST_API_URL", "http://localhost:8000")
TEST_EMAIL = os.getenv("TEST_EMAIL", "test@example.com")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "testpass123")
TEST_NAME = os.getenv("TEST_NAME", "Test User")
TEST_USERNAME = os.getenv("TEST_USERNAME", "testuser")


def api(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f"{BASE}{path}", data=body, headers=headers, method=method)
    try:
        resp = urllib.request.urlopen(req)
        return json.loads(resp.read().decode()), resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return json.loads(body) if body else {"detail": f"HTTP {e.code}"}, e.code
        except Exception:
            return {"detail": body or f"HTTP {e.code}"}, e.code


# 1. Health
r, s = api("GET", "/health")
print(f"[{s}] Health: {r['status']}")

# 2. Register
r, s = api("POST", "/api/v1/auth/register", {
    "full_name": TEST_NAME,
    "email": TEST_EMAIL,
    "username": TEST_USERNAME,
    "password": TEST_PASSWORD,
})
if s == 201:
    token = r["access_token"]
    print(f"[{s}] Register: OK - {r['user']['full_name']}")
elif s == 400 and "already" in str(r):
    r, s = api("POST", "/api/v1/auth/login", {"username": TEST_USERNAME, "password": TEST_PASSWORD})
    token = r["access_token"]
    print(f"[{s}] Login: OK - {r['user']['full_name']}")
else:
    print(f"[{s}] Register: {r}")
    token = None

if not token:
    print("No token, exiting")
    exit(1)

# 3. Profile
r, s = api("GET", "/api/v1/auth/me", token=token)
print(f"[{s}] Profile: {r.get('full_name', r)}")

# 4. Face status
r, s = api("GET", "/api/v1/face/status", token=token)
print(f"[{s}] Face status: {r}")

# 5. Email summary
r, s = api("GET", "/api/v1/email/summary", token=token)
print(f"[{s}] Email summary: {r}")

# 6. Voice command
r, s = api("POST", "/api/v1/email/voice-command", {"text": "check inbox"}, token=token)
print(f"[{s}] Voice 'check inbox': {r.get('text', r)[:80]}")

# 7. Voice command - help
r, s = api("POST", "/api/v1/email/voice-command", {"text": "help"}, token=token)
print(f"[{s}] Voice 'help': {r.get('text', r)[:80]}")

# 8. AI parse command
r, s = api("POST", "/api/v1/email/ai/parse-command", {"text": "send email to test@example.com"}, token=token)
print(f"[{s}] AI parse 'send email to test@example.com': {r}")

# 9. AI search
r, s = api("POST", "/api/v1/email/ai/search", {"query": "test", "limit": 5}, token=token)
print(f"[{s}] AI search 'test': {r}")

# 10. AI summarize
r, s = api("POST", "/api/v1/email/ai/summarize", {"body": "This is a test email about a meeting tomorrow at 3pm."}, token=token)
print(f"[{s}] AI summarize: {r}")

# 11. AI compose
r, s = api("POST", "/api/v1/email/ai/compose", {
    "recipient": "test@example.com",
    "subject_hint": "Meeting",
    "body_hint": "Let us meet tomorrow",
    "tone": "professional",
}, token=token)
print(f"[{s}] AI compose: subject={r.get('subject', 'N/A')[:50]}")

print("\nAll tests complete!")
