"""Conversational AI / NLP Patient Information Assistant service."""

from datetime import date, datetime
import re
import threading
from typing import Any, Dict, List, Optional, Tuple
import uuid

from pydantic import ValidationError

from app.schemas import PatientBase, calculate_age, normalize_mobile

REQUIRED_FIELDS = [
    "full_name",
    "date_of_birth",
    "gender",
    "mobile_number",
    "email",
    "address",
    "emergency_contact",
]

FIELD_LABELS = {
    "full_name": "Full Name",
    "date_of_birth": "Date of Birth",
    "gender": "Gender",
    "mobile_number": "Mobile Number",
    "email": "Email Address",
    "address": "Residential Address",
    "emergency_contact": "Emergency Contact (Name & Phone)",
    "blood_group": "Blood Group (optional)",
}

_MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_CONFIRM_WORDS = {
    "confirm", "confirmed", "yes", "y", "yeah", "yep", "proceed", "save",
    "submit", "looks good", "all good", "correct", "ok confirm", "yes confirm",
    "register now", "go ahead",
}

_SESSION_LOCK = threading.Lock()
_SESSIONS: Dict[str, Dict[str, Any]] = {}


def reset_session(session_id: str) -> None:
    with _SESSION_LOCK:
        _SESSIONS.pop(session_id, None)


def _get_or_init_session(session_id: Optional[str], current_draft: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    sid = session_id or str(uuid.uuid4())
    with _SESSION_LOCK:
        state = _SESSIONS.get(sid)
        if state is None:
            state = {"draft": {}, "last_asked_field": None, "asked_blood_group": False}
            _SESSIONS[sid] = state
        # Merge non-empty client draft values so UI edits stay synchronized with AI context
        for k, v in (current_draft or {}).items():
            if v not in (None, "", []):
                state["draft"][k] = v
        return sid, {
            "draft": dict(state["draft"]),
            "last_asked_field": state.get("last_asked_field"),
            "asked_blood_group": state.get("asked_blood_group", False),
        }


def _save_session(sid: str, draft: Dict[str, Any], last_asked_field: Optional[str], asked_blood_group: bool) -> None:
    with _SESSION_LOCK:
        _SESSIONS[sid] = {
            "draft": dict(draft),
            "last_asked_field": last_asked_field,
            "asked_blood_group": asked_blood_group,
        }


def _parse_date_string(text: str) -> Optional[date]:
    """Parse common ISO, numeric, and month-name date formats into a date object."""
    # ISO YYYY-MM-DD
    m_iso = re.search(r"\b((?:19|20)\d{2})[-/](\d{1,2})[-/](\d{1,2})\b", text)
    if m_iso:
        try:
            return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except ValueError:
            pass

    # Day MonthName Year (e.g. 14 May 1992, 14th May, 1992)
    m_dmy = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9}),?\s+((?:19|20)\d{2})\b",
        text,
        re.IGNORECASE,
    )
    if m_dmy:
        month = _MONTHS.get(m_dmy.group(2).lower())
        if month:
            try:
                return date(int(m_dmy.group(3)), month, int(m_dmy.group(1)))
            except ValueError:
                pass

    # MonthName Day Year (e.g. May 14, 1992)
    m_mdy = re.search(
        r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+((?:19|20)\d{2})\b",
        text,
        re.IGNORECASE,
    )
    if m_mdy:
        month = _MONTHS.get(m_mdy.group(1).lower())
        if month:
            try:
                return date(int(m_mdy.group(3)), month, int(m_mdy.group(2)))
            except ValueError:
                pass

    # DD/MM/YYYY or DD-MM-YYYY or MM/DD/YYYY
    m_num = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/]((?:19|20)\d{2})\b", text)
    if m_num:
        p1, p2, yr = int(m_num.group(1)), int(m_num.group(2)), int(m_num.group(3))
        # Prefer DD/MM/YYYY unless first > 12 is false and second > 12
        candidates = [(yr, p2, p1), (yr, p1, p2)]
        for y, m, d in candidates:
            try:
                return date(y, m, d)
            except ValueError:
                continue
    return None


def _extract_blood_group(text: str) -> Optional[str]:
    m_word = re.search(
        r"\b(AB|A|B|O)\s*(positive|negative|\+|\-)(?=$|[\s,.;!?\)\]])",
        text,
        re.IGNORECASE,
    )
    if m_word:
        abo = m_word.group(1).upper()
        rh = "+" if m_word.group(2).lower() in {"+", "positive"} else "-"
        return f"{abo}{rh}"
    return None


def _extract_gender(text: str, direct_reply: bool = False) -> Optional[str]:
    lower = text.lower()
    if re.search(r"\bprefer\s+not\s+to\s+say\b", lower):
        return "Prefer not to say"
    if re.search(r"\b(female|woman|girl|lady)\b", lower):
        return "Female"
    if re.search(r"\b(male|man|boy|gentleman)\b", lower):
        return "Male"
    if re.search(r"\bother\b", lower) and (direct_reply or "gender" in lower):
        return "Other"
    if direct_reply:
        token = lower.strip()
        if token in {"m", "male"}:
            return "Male"
        if token in {"f", "female"}:
            return "Female"
    return None


def _extract_email(text: str) -> Optional[str]:
    m = re.search(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b", text)
    return m.group(0).lower() if m else None


def _extract_emergency_and_mobile(
    text: str, last_asked: Optional[str]
) -> Tuple[Optional[str], Optional[str]]:
    """Separate emergency contact info from the patient's own mobile number."""
    emergency_val: Optional[str] = None
    mobile_val: Optional[str] = None

    # Look for explicit emergency contact segment
    em_match = re.search(
        r"(?:emergency(?:\s+contact)?(?:\s+is)?|ice|guardian|next\s+of\s+kin)\s*[:\-]?\s*"
        r"([A-Za-z][A-Za-z\s\.\'\-,]{1,60}?\s*[\(\-]?\s*(?:\+?\d[\d\s\-\(\)]{8,17}\d)\)?|\+?\d[\d\s\-\(\)]{8,17}\d)",
        text,
        re.IGNORECASE,
    )
    remaining_text = text
    if em_match:
        emergency_val = re.sub(r"\s+", " ", em_match.group(1)).strip(" ,.;")
        remaining_text = text[:em_match.start()] + " " + text[em_match.end():]
    elif last_asked == "emergency_contact":
        digits = re.sub(r"\D", "", text)
        if len(digits) >= 10:
            emergency_val = re.sub(r"\s+", " ", text).strip(" ,.")
            remaining_text = ""

    # Look for explicit mobile/phone label first in remaining_text
    mob_labeled = re.search(
        r"(?:mobile(?:\s+number)?|phone(?:\s+number)?|cell|contact(?:\s+no|\s+number)?|tel)\s*[:\-]?\s*(\+?\d[\d\s\-\(\)]{8,17}\d)",
        remaining_text,
        re.IGNORECASE,
    )
    if mob_labeled:
        mobile_val = normalize_mobile(mob_labeled.group(1))
    else:
        # Fallback: first standalone 10-15 digit phone number not inside emergency segment
        for candidate in re.findall(r"(\+?\d[\d\s\-\(\)]{8,17}\d)", remaining_text):
            norm = normalize_mobile(candidate)
            if 10 <= len(norm.lstrip("+")) <= 15:
                mobile_val = norm
                break

    return mobile_val, emergency_val


def _extract_name(text: str, last_asked: Optional[str]) -> Optional[str]:
    patterns = [
        r"(?:patient(?:\s+full)?\s+name|full\s+name|name)\s*(?:is|:|\-)\s*([A-Za-z][A-Za-z\s\.\'\-]{1,80}?)(?=\s*(?:,|;|\b(?:dob|born|date\s+of\s+birth|age|gender|male|female|mobile|phone|email|address|lives|emergency|blood)\b|$))",
        r"(?:register|enroll|add\s+patient)\s+(?:patient\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-zA-Z\.\'\-]+){1,3})(?=\s*(?:,|;|\b(?:dob|born|male|female|mobile|phone|email|address|lives|emergency|blood)\b|$))",
        r"(?:i\s+am|i'm|this\s+is)\s+([A-Za-z][A-Za-z\s\.\'\-]{2,60}?)(?=\s*(?:,|;|\band\b|\bmy\b|\bborn\b|\bmale\b|\bfemale\b|$))",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            candidate = re.sub(r"\s+", " ", m.group(1)).strip(" ,.")
            if len(candidate) >= 2 and not re.search(r"\d", candidate):
                return candidate.title() if candidate.islower() else candidate

    if last_asked == "full_name":
        cleaned = re.sub(r"\s+", " ", text).strip(" ,.")
        if 2 <= len(cleaned) <= 100 and re.match(r"^[A-Za-z][A-Za-z\s\.\'\-]+$", cleaned):
            return cleaned.title() if cleaned.islower() else cleaned
    return None


def _extract_address(text: str, last_asked: Optional[str]) -> Optional[str]:
    m = re.search(
        r"(?:residential\s+address|address|lives\s+at|living\s+at|residing\s+at|staying\s+at)\s*(?:is|:|\-)?\s*"
        r"(.+?)(?=\s*(?:;|\b(?:emergency|blood\s+group|email|mobile|phone|dob|date\s+of\s+birth|gender)\b|$))",
        text,
        re.IGNORECASE,
    )
    if m:
        addr = re.sub(r"\s+", " ", m.group(1)).strip(" ,.")
        if len(addr) >= 5:
            return addr

    if last_asked == "address":
        cleaned = re.sub(r"\s+", " ", text).strip()
        if len(cleaned) >= 5:
            return cleaned
    return None


def _validate_single_field(field: str, value: Any) -> Optional[str]:
    """Validate an individual field using the authoritative PatientBase rules."""
    validators = {
        "full_name": PatientBase.validate_full_name,
        "date_of_birth": lambda v: PatientBase.validate_dob(date.fromisoformat(v) if isinstance(v, str) else v),
        "gender": PatientBase.validate_gender,
        "mobile_number": PatientBase.validate_mobile,
        "email": lambda v: str(v) if _extract_email(str(v)) else (_ for _ in ()).throw(ValueError("Please provide a valid email address.")),
        "address": PatientBase.validate_address,
        "emergency_contact": PatientBase.validate_emergency_contact,
        "blood_group": PatientBase.validate_blood_group,
    }
    fn = validators.get(field)
    if not fn:
        return None
    try:
        fn(value)
        return None
    except (ValueError, ValidationError) as exc:
        return str(exc)


def process_assistant_message(
    *,
    message: str,
    session_id: Optional[str] = None,
    current_draft: Optional[Dict[str, Any]] = None,
    confirm_requested: bool = False,
) -> Dict[str, Any]:
    """
    Parse conversational input, update structured patient draft, validate fields,
    identify missing fields, and manage confirmation before saving.
    """
    sid, state = _get_or_init_session(session_id, current_draft or {})
    draft = state["draft"]
    last_asked = state["last_asked_field"]
    asked_blood_group = state["asked_blood_group"]

    text = message.strip()
    lower = text.lower().strip(" .!")
    newly_captured: List[str] = []
    validation_errors: Dict[str, str] = {}

    # Check if user wants to reset conversation
    if lower in {"reset", "start over", "clear", "new patient"}:
        reset_session(sid)
        return {
            "session_id": sid,
            "reply": (
                "Started a fresh registration session. Please share the patient's details — "
                "you can type everything in one message (e.g., name, DOB, gender, mobile, email, address, emergency contact) "
                "or start with the patient's Full Name."
            ),
            "extracted_fields": {},
            "newly_captured_fields": [],
            "missing_required_fields": list(REQUIRED_FIELDS),
            "validation_errors": {},
            "ready_for_confirmation": False,
            "user_confirmed": False,
            "completion_percentage": 0,
        }

    # Allow skipping optional blood group when asked
    if last_asked == "blood_group" and lower in {"skip", "none", "unknown", "na", "n/a", "no", "don't know", "dont know"}:
        asked_blood_group = True
        last_asked = None
    else:
        # Extract fields from current message
        extracted_candidates: Dict[str, Any] = {}

        name = _extract_name(text, last_asked)
        if name:
            extracted_candidates["full_name"] = name

        dob = _parse_date_string(text)
        if dob is not None:
            extracted_candidates["date_of_birth"] = dob.isoformat()

        gender = _extract_gender(text, direct_reply=(last_asked == "gender"))
        if gender:
            extracted_candidates["gender"] = gender

        email = _extract_email(text)
        if email:
            extracted_candidates["email"] = email

        mobile, emergency = _extract_emergency_and_mobile(text, last_asked)
        if mobile:
            extracted_candidates["mobile_number"] = mobile
        if emergency:
            extracted_candidates["emergency_contact"] = emergency

        address = _extract_address(text, last_asked)
        if address:
            extracted_candidates["address"] = address

        bg = _extract_blood_group(text)
        if bg:
            extracted_candidates["blood_group"] = bg

        for field, val in extracted_candidates.items():
            err = _validate_single_field(field, val)
            if err:
                validation_errors[field] = err
            else:
                if field == "date_of_birth":
                    dob_obj = date.fromisoformat(val)
                    draft["date_of_birth"] = val
                    draft["age"] = calculate_age(dob_obj)
                else:
                    draft[field] = val
                newly_captured.append(field)

    if not draft.get("registration_date"):
        draft["registration_date"] = date.today().isoformat()

    missing = [f for f in REQUIRED_FIELDS if not draft.get(f)]
    completed_count = len(REQUIRED_FIELDS) - len(missing)
    completion_pct = int(round((completed_count / len(REQUIRED_FIELDS)) * 100))

    ready_for_confirmation = len(missing) == 0 and len(validation_errors) == 0
    user_confirmed = False

    if ready_for_confirmation and (confirm_requested or lower in _CONFIRM_WORDS):
        user_confirmed = True
        _save_session(sid, draft, None, asked_blood_group)
        reply = (
            f"Confirmed! All details for **{draft['full_name']}** are verified and ready. "
            "Running duplicate detection and preparing registration..."
        )
        return {
            "session_id": sid,
            "reply": reply,
            "extracted_fields": draft,
            "newly_captured_fields": newly_captured,
            "missing_required_fields": [],
            "validation_errors": validation_errors,
            "ready_for_confirmation": True,
            "user_confirmed": True,
            "completion_percentage": 100,
        }

    # Build intelligent next prompt
    next_field: Optional[str] = None
    parts: List[str] = []

    if newly_captured:
        captured_names = ", ".join(FIELD_LABELS.get(f, f) for f in newly_captured)
        parts.append(f"Captured {captured_names} and auto-filled the registration form.")

    if validation_errors:
        err_msgs = "; ".join(f"{FIELD_LABELS.get(k, k)}: {v}" for k, v in validation_errors.items())
        parts.append(f"Please fix the following issue(s): {err_msgs}")

    if missing:
        next_field = missing[0]
        question_prompts = {
            "full_name": "What is the patient's **Full Name**?",
            "date_of_birth": "What is the patient's **Date of Birth** (e.g., `1992-05-14` or `14 May 1992`)?",
            "gender": "What is the patient's **Gender** (Male, Female, Other, or Prefer not to say)?",
            "mobile_number": "What is the patient's **Mobile Number** (10-15 digits)?",
            "email": "What is the patient's **Email Address**?",
            "address": "What is the patient's full **Residential Address**?",
            "emergency_contact": "Who is the **Emergency Contact** (Name and 10+ digit phone number)?",
        }
        if len(missing) > 1 and not newly_captured and not parts:
            parts.append("I can help you register this patient step by step or all at once.")
        parts.append(question_prompts[next_field])
    elif not draft.get("blood_group") and not asked_blood_group:
        next_field = "blood_group"
        asked_blood_group = True
        parts.append(
            "All required fields are complete! Optionally, what is the patient's **Blood Group** "
            "(e.g., A+, O-, AB+), or reply **skip** to review and confirm?"
        )
    else:
        next_field = None
        summary = (
            f"All required details are ready for confirmation:\n"
            f"- **Name:** {draft.get('full_name')}\n"
            f"- **DOB & Age:** {draft.get('date_of_birth')} ({draft.get('age')} yrs)\n"
            f"- **Gender:** {draft.get('gender')}\n"
            f"- **Mobile:** {draft.get('mobile_number')}\n"
            f"- **Email:** {draft.get('email')}\n"
            f"- **Address:** {draft.get('address')}\n"
            f"- **Emergency Contact:** {draft.get('emergency_contact')}\n"
            f"- **Blood Group:** {draft.get('blood_group') or 'Not specified'}\n\n"
            f"Please review the pre-filled form and reply **confirm** (or click **Register Patient**) "
            f"to run duplicate checks and save the record."
        )
        parts.append(summary)

    _save_session(sid, draft, next_field, asked_blood_group)

    return {
        "session_id": sid,
        "reply": "\n\n".join(parts),
        "extracted_fields": draft,
        "newly_captured_fields": newly_captured,
        "missing_required_fields": missing,
        "validation_errors": validation_errors,
        "ready_for_confirmation": ready_for_confirmation,
        "user_confirmed": user_confirmed,
        "completion_percentage": completion_pct,
    }
