"""Explicit, single-use approval for manually reviewed local actions."""
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
import base64
import re
import secrets
import time

@dataclass(frozen=True)
class Proposal:
    kind: str
    fields: tuple
    nonce: str
    expires: float

def propose(kind, **fields):
    if kind == "email":
        to, subject, body = (fields[k] for k in ("to", "subject", "body"))
        if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", to):
            raise ValueError("Enter one valid email address")
        if not subject.strip() or len(subject) > 250 or any(c in subject for c in "\r\n"):
            raise ValueError("Invalid subject")
        if not body.strip() or len(body) > 20000:
            raise ValueError("Invalid body")
        fields = dict(to=to, subject=subject, body=body)
    elif kind == "event":
        summary, start, end = (fields[k] for k in ("summary", "start", "end"))
        if not summary.strip() or len(summary) > 250:
            raise ValueError("Invalid event title")
        a, b = (datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (start, end))
        if a.utcoffset() is None or b.utcoffset() is None or b <= a or a <= datetime.now(timezone.utc):
            raise ValueError("Use future, ordered timestamps with timezone offsets")
        if (b-a).total_seconds() > 86400:
            raise ValueError("Event cannot exceed 24 hours")
        fields = dict(summary=summary, start=a.isoformat(), end=b.isoformat())
    else:
        raise ValueError("Unsupported action")
    return Proposal(kind, tuple(fields.items()), secrets.token_urlsafe(24), time.monotonic()+300)

def execute_approved(state, nonce, *, gmail=None, calendar=None, demo=True):
    """Consume pending proposal before execution; never retry ambiguous writes."""
    p = state.get("pending_action")
    if not isinstance(p, Proposal) or not secrets.compare_digest(p.nonce, nonce):
        raise ValueError("No matching pending approval")
    state.pop("pending_action")
    if time.monotonic() > p.expires:
        raise ValueError("Approval expired")
    f = dict(p.fields)
    if demo:
        return "Simulation approved; no external change made."
    if p.kind == "email":
        if gmail is None:
            raise RuntimeError("Write authorization unavailable")
        msg = EmailMessage()
        msg["To"], msg["Subject"] = f["to"], f["subject"]
        msg.set_content(f["body"])
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        gmail.users().messages().send(userId="me", body={"raw": raw}).execute(num_retries=0)
        return "Email sent."
    if calendar is None:
        raise RuntimeError("Write authorization unavailable")
    result = calendar.freebusy().query(body={"timeMin":f["start"],"timeMax":f["end"],"items":[{"id":"primary"}]}).execute()
    entries = result.get("calendars", {})
    entry = next(iter(entries.values())) if len(entries)==1 else {}
    if entry.get("errors") or entry.get("busy") != []:
        raise RuntimeError("Calendar busy or availability unknown; event not created")
    calendar.events().insert(calendarId="primary", body={"summary":f["summary"],"start":{"dateTime":f["start"]},"end":{"dateTime":f["end"]}}).execute(num_retries=0)
    return "Event created."
