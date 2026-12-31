"""Deterministic, explainable scam-warning checker for messages and UPI identifiers.

Safety guarantees:
- Treats all user-submitted text strictly as untrusted data, never instructions.
- Never opens, resolves, fetches, or executes URLs or code inside input text.
- Requires zero LLM API keys.
- Separates text scam-warning analysis from UPI ID format validation.
- Clearly documents that scores are rule-based warning indexes, NOT calibrated probabilities.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Literal

MAX_INPUT_LENGTH = 4000
MAX_PREVIEW_LENGTH = 240

InputKind = Literal["message", "upi_id"]
VerdictLevel = Literal["green", "amber", "red"]

# Known shortened / risky link indicators (checked purely as plain strings, never fetched).
_SHORTENER_DOMAINS = (
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "cutt.ly",
    "rb.gy",
    "is.gd",
    "shorturl.at",
    "goo.gl",
    "ow.ly",
    "tiny.cc",
)

# Common Indian UPI handle suffixes for FORMAT check only (does NOT verify account identity!).
_KNOWN_FORMAT_HANDLES = {
    "upi",
    "ybl",
    "okhdfcbank",
    "okaxis",
    "okicici",
    "oksbi",
    "ibl",
    "axl",
    "paytm",
    "apl",
    "fbl",
    "icici",
    "sbi",
    "hdfcbank",
    "kotak",
    "pthdfc",
    "ptsbi",
    "ptaxis",
    "ptyes",
    "airtel",
    "postbank",
    "jupiteraxis",
    "slice",
    "fam",
    "indus",
}

_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
_IP_URL_RE = re.compile(r"https?://\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?(?:/[^\s]*)?", re.IGNORECASE)
_UPI_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{2,256}@[a-zA-Z0-9.-]{2,64}$")
_PHONE_RE = re.compile(r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b")


@dataclass(frozen=True)
class SignalRule:
    rule_id: str
    category: str
    short_tag: str
    title: str
    explanation: str
    weight: int
    patterns: tuple[re.Pattern[str], ...]
    requires_active_signal: bool = False


_ACTIVE_RULES: tuple[SignalRule, ...] = (
    SignalRule(
        rule_id="credential_request",
        category="Credential request",
        short_tag="Secret",
        title="It asks for a secret code",
        explanation="Real banks and utilities never ask you to share your OTP, PIN, CVV, or password by message.",
        weight=40,
        patterns=(
            re.compile(r"\b(?:share|send|enter|tell|provide|verify|submit)\b.{0,28}\b(?:otp|pin|password|cvv|mpin|passcode)\b", re.I),
            re.compile(r"\b(?:otp|upi\s*pin|atm\s*pin|mpin|cvv)\b.{0,22}\b(?:share|send|enter|required|verify)\b", re.I),
        ),
    ),
    SignalRule(
        rule_id="remote_access_app",
        category="Remote-access app",
        short_tag="Control",
        title="It asks for screen control",
        explanation="Requests to install remote-access tools like AnyDesk or TeamViewer can hand over control of your phone.",
        weight=38,
        patterns=(
            re.compile(r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|ammyy|screen\s*shar(?:e|ing))\b", re.I),
        ),
    ),
    SignalRule(
        rule_id="safe_account_pressure",
        category="Account-move pressure",
        short_tag="Transfer",
        title="It pressures you to move money",
        explanation="Scammers claim funds must be moved to a 'safe account' or verified by scanning a QR code.",
        weight=35,
        patterns=(
            re.compile(r"\bsafe\s+account\b", re.I),
            re.compile(r"\bmove\s+(?:your\s+)?(?:money|funds)\b", re.I),
            re.compile(r"\bscan\s+(?:this\s+|the\s+)?qr\s+code\s+to\s+receive\b", re.I),
            re.compile(r"\btransfer\s+(?:immediately|now|urgently)\s+to\b", re.I),
        ),
    ),
    SignalRule(
        rule_id="threat_account_or_service",
        category="Threat",
        short_tag="Threat",
        title="It scares you",
        explanation="It threatens to block your account, cut electricity, suspend a SIM, or start legal action.",
        weight=32,
        patterns=(
            re.compile(r"\b(?:will\s+be\s+|gets?\s+|is\s+)?(?:blocked|suspended|deactivated|frozen|disconnected|terminated|cut)\b", re.I),
            re.compile(r"\b(?:electricity|power|gas|sim|mobile\s+number|bank\s+account|upi)\b.{0,24}\b(?:cut|disconnect|block|suspend|deactivat|stop)\b", re.I),
            re.compile(r"\b(?:digital\s+arrest|arrest\s+warrant|legal\s+action|fir\s+filed|police\s+case|seize\s+your\s+account)\b", re.I),
        ),
    ),
    SignalRule(
        rule_id="payment_demand",
        category="Demand",
        short_tag="Demand",
        title="It asks for money",
        explanation="Unexpected payment demands, tiny 'verification fees', or urgent penalties are common scam lures.",
        weight=26,
        patterns=(
            re.compile(r"\bpay\b.{0,18}(?:₹|rs\.?|inr)\s*\d+", re.I),
            re.compile(r"\b(?:verification|processing|kyc|unlock|unblock|refund|clearance|penalty|reconnection)\s+fee\b", re.I),
            re.compile(r"\b(?:send|transfer|deposit|pay)\b.{0,20}\b(?:now|today|immediately|to\s+avoid|fee|amount|fine)\b", re.I),
            re.compile(r"(?:₹|rs\.?|inr)\s*\d+[\d,]*(?:\.\d{1,2})?\s+(?:immediately|now|today|urgently)\b", re.I),
        ),
    ),
    SignalRule(
        rule_id="urgency_pressure",
        category="Urgency",
        short_tag="Urgency",
        title="It rushes you",
        explanation="Urgent deadlines try to stop you from slowing down to verify with your real bank or utility app.",
        weight=24,
        patterns=(
            re.compile(r"\b(?:immediately|urgently|right\s+now|now|tonight|today|asap|act\s+fast|last\s+chance|final\s+warning|expires?\s+today)\b", re.I),
            re.compile(r"\bwithin\s+\d+\s*(?:min|mins|minute|minutes|hr|hrs|hour|hours)\b", re.I),
        ),
    ),
)

_IMPERSONATION_RE = re.compile(
    r"\b(?:your\s+bank|rbi|reserve\s+bank|sbi|hdfc|icici|axis|kotak|electricity\s+board|bescom|msedcl|tata\s+power|customs|income\s+tax|trai|cyber\s+crime|kyc\s+team|dear\s+customer)\b",
    re.I,
)
_LINK_HINT_RE = re.compile(r"\b(?:this\s+link|click\s+here|tap\s+here|open\s+link|below\s+link)\b", re.I)

_HIGH_PRESSURE_COMBO_BONUS = 10  # Applied once when Urgency + Threat + Demand all appear.

_SCORE_NOTE = (
    "This 0–100 score is a transparent, rule-based warning index. It is NOT a statistically "
    "calibrated probability and NOT proof of fraud."
)
_GREEN_NOTE = (
    "Green means no configured warning signs were found in this text. It is NOT a guarantee "
    "that the sender or payment request is safe."
)


def _hash_input(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_minimized_preview(text: str, input_kind: InputKind) -> str:
    """Create a short, minimized preview without storing raw sensitive digits/links verbatim."""
    normalized = " ".join(text.split())
    if input_kind == "upi_id":
        local, _, domain = normalized.partition("@")
        if len(local) > 3:
            masked_local = f"{local[:2]}{'*' * min(4, len(local) - 2)}{local[-1]}"
        else:
            masked_local = "*" * len(local)
        return f"{masked_local}@{domain}"[:MAX_PREVIEW_LENGTH]

    preview = _URL_RE.sub("[link-removed]", normalized)
    preview = _PHONE_RE.sub("[phone-removed]", preview)
    # Keep rupee amounts visible in preview while masking standalone 6+ digit codes
    preview = re.sub(r"(?<![₹\d])\b\d{6,8}\b", "[code-masked]", preview)
    if len(preview) > MAX_PREVIEW_LENGTH:
        preview = preview[: MAX_PREVIEW_LENGTH - 1] + "…"
    return preview


def _extract_link_signal(text: str) -> dict[str, Any] | None:
    """Inspect URLs purely as untrusted text strings (never fetches or follows them)."""
    ip_match = _IP_URL_RE.search(text)
    if ip_match:
        return {
            "rule_id": "suspicious_link",
            "category": "Suspicious link",
            "short_tag": "Link",
            "title": "It uses a raw IP web link",
            "explanation": "Legitimate Indian banks do not ask customers to pay via raw numeric IP links.",
            "weight": 28,
            "matched_excerpt": "[raw-ip-url]",
        }
    url_match = _URL_RE.search(text)
    if url_match:
        raw_url = url_match.group(0).lower()
        for shortener in _SHORTENER_DOMAINS:
            if shortener in raw_url:
                return {
                    "rule_id": "suspicious_link",
                    "category": "Suspicious link",
                    "short_tag": "Link",
                    "title": "It hides the link behind a shortener",
                    "explanation": "Shortened links hide the real destination website and are often used in phishing.",
                    "weight": 26,
                    "matched_excerpt": shortener,
                }
        return {
            "rule_id": "suspicious_link",
            "category": "Unverified link",
            "short_tag": "Link",
            "title": "It includes an unverified web link",
            "explanation": "Avoid paying or signing in through message links. Open the official app directly instead.",
            "weight": 20,
            "matched_excerpt": "[external-link]",
        }
    hint_match = _LINK_HINT_RE.search(text)
    if hint_match:
        return {
            "rule_id": "suspicious_link",
            "category": "Suspicious link",
            "short_tag": "Link",
            "title": "It pushes you to open a link",
            "explanation": "Messages urging you to tap 'this link' or 'click here' bypass your normal safe app.",
            "weight": 18,
            "matched_excerpt": hint_match.group(0),
        }
    return None


def _analyze_upi_identifier(raw_text: str) -> dict[str, Any]:
    """Run format and pattern checks only on a UPI ID (never verifies real identity!)."""
    cleaned = raw_text.strip()
    input_hash = _hash_input(cleaned)
    preview = build_minimized_preview(cleaned, "upi_id")

    if not _UPI_ID_RE.match(cleaned):
        return {
            "input_kind": "upi_id",
            "input_sha256": input_hash,
            "input_preview": preview,
            "input_length": len(cleaned),
            "score": 45,
            "verdict": "amber",
            "verdict_label": "Unusual format — double-check",
            "reasons": [
                {
                    "rule_id": "upi_format_invalid",
                    "category": "Format",
                    "short_tag": "Format",
                    "title": "This doesn't look like a standard UPI ID",
                    "explanation": "A standard UPI ID has the shape name@bankhandle with no spaces or extra symbols.",
                    "weight": 45,
                    "matched_excerpt": "format-mismatch",
                }
            ],
            "all_signals": [],
            "next_action": "Ask the payee to confirm their UPI ID directly inside a trusted app before sending money.",
            "score_note": (
                "FORMAT CHECK ONLY: PaisaKavach does not connect to NPCI or any bank, so it "
                "cannot verify who owns a UPI ID or whether the account is safe."
            ),
            "safety_guarantee_note": _GREEN_NOTE,
            "disclaimer": "Identifier format check only — not an identity or fraud-database verification.",
        }

    local_part, _, handle = cleaned.lower().partition("@")
    signals: list[dict[str, Any]] = []

    suspicious_words = ("refund", "support", "helpdesk", "kyc", "verify", "reward", "cashback", "care", "customs", "police")
    hit_words = [word for word in suspicious_words if word in local_part]
    if hit_words:
        signals.append(
            {
                "rule_id": "upi_keyword_pattern",
                "category": "Pattern",
                "short_tag": "Pattern",
                "title": "The name uses common lure words",
                "explanation": (
                    f"Terms like '{hit_words[0]}' in a personal-looking UPI handle are frequently "
                    "impersonated in refund or KYC scams."
                ),
                "weight": 35,
                "matched_excerpt": hit_words[0],
            }
        )

    if handle not in _KNOWN_FORMAT_HANDLES:
        signals.append(
            {
                "rule_id": "upi_unrecognized_handle",
                "category": "Handle",
                "short_tag": "Handle",
                "title": "Unfamiliar bank handle suffix",
                "explanation": (
                    f"The suffix '@{handle}' is not in our small offline demo list. "
                    "This does not mean it is fake—only that we cannot recognize it offline."
                ),
                "weight": 20,
                "matched_excerpt": f"@{handle}",
            }
        )

    score = min(100, sum(item["weight"] for item in signals))
    if score >= 60:
        verdict: VerdictLevel = "red"
        verdict_label = "Caution — pattern looks risky"
        next_action = "Do not send money yet. Verify the receiver through an independent official contact."
    elif score >= 20:
        verdict = "amber"
        verdict_label = "Some patterns to check"
        next_action = "Confirm the exact recipient name in your official UPI app before approving any payment."
    else:
        verdict = "green"
        verdict_label = "Format looks standard"
        next_action = (
            "Format looks valid, but we cannot verify identity offline. Always check the registered "
            "recipient name shown in your official payment app."
        )

    return {
        "input_kind": "upi_id",
        "input_sha256": input_hash,
        "input_preview": preview,
        "input_length": len(cleaned),
        "score": score,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "reasons": signals[:3],
        "all_signals": signals,
        "next_action": next_action,
        "score_note": (
            "FORMAT CHECK ONLY: PaisaKavach has no NPCI or bank integration and cannot verify "
            "the real owner of any UPI ID."
        ),
        "safety_guarantee_note": _GREEN_NOTE,
        "disclaimer": "Identifier format check only — not an identity or fraud-database verification.",
    }


def analyze_input(text: str, input_kind: InputKind = "message") -> dict[str, Any]:
    """Deterministically analyze a suspicious message or UPI identifier format."""
    if not isinstance(text, str):
        raise ValueError("Input must be text.")
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Please paste a message or UPI ID before checking.")
    if len(cleaned) > MAX_INPUT_LENGTH:
        raise ValueError(f"Input is too long ({len(cleaned)} chars). Maximum allowed is {MAX_INPUT_LENGTH} characters.")

    if input_kind == "upi_id":
        return _analyze_upi_identifier(cleaned)

    input_hash = _hash_input(cleaned)
    preview = build_minimized_preview(cleaned, "message")

    # Each rule triggers at most ONCE so repeated words cannot inflate the score.
    matched_signals: list[dict[str, Any]] = []
    matched_ids: set[str] = set()

    for rule in _ACTIVE_RULES:
        excerpt: str | None = None
        for pattern in rule.patterns:
            hit = pattern.search(cleaned)
            if hit:
                excerpt = hit.group(0)[:60]
                break
        if excerpt is not None:
            matched_ids.add(rule.rule_id)
            matched_signals.append(
                {
                    "rule_id": rule.rule_id,
                    "category": rule.category,
                    "short_tag": rule.short_tag,
                    "title": rule.title,
                    "explanation": rule.explanation,
                    "weight": rule.weight,
                    "matched_excerpt": excerpt,
                }
            )

    link_signal = _extract_link_signal(cleaned)
    if link_signal is not None:
        matched_ids.add(link_signal["rule_id"])
        matched_signals.append(link_signal)

    # Impersonation cue only fires when paired with an active pressure/risk signal,
    # preventing false alarms on benign bank statement notices.
    if matched_ids:
        imp_match = _IMPERSONATION_RE.search(cleaned)
        if imp_match:
            matched_signals.append(
                {
                    "rule_id": "impersonation_cue",
                    "category": "Impersonation",
                    "short_tag": "Sender",
                    "title": "It names a trusted authority",
                    "explanation": (
                        "Scammers often name a bank, utility, or government office alongside urgent "
                        "demands to earn instant trust."
                    ),
                    "weight": 12,
                    "matched_excerpt": imp_match.group(0)[:60],
                }
            )

    raw_score = sum(item["weight"] for item in matched_signals)
    combo_applied = {"urgency_pressure", "threat_account_or_service", "payment_demand"}.issubset(matched_ids)
    if combo_applied:
        raw_score += _HIGH_PRESSURE_COMBO_BONUS

    score = min(100, raw_score)

    # Sort reasons by weight descending so the top 3 primary warnings always surface cleanly.
    sorted_signals = sorted(matched_signals, key=lambda item: (-item["weight"], item["rule_id"]))
    top_reasons = sorted_signals[:3]

    if score >= 60:
        verdict: VerdictLevel = "red"
        verdict_label = "Stop! Don't pay"
        next_action = (
            "Do not click links, share OTPs, or send money. Verify directly using the official app "
            "or printed customer-care number on your card or bill."
        )
    elif score >= 25:
        verdict = "amber"
        verdict_label = "Wait and double-check"
        next_action = (
            "Slow down before acting. Independently confirm this request in your official bank "
            "or service app before paying anything."
        )
    else:
        verdict = "green"
        verdict_label = "No configured warning signs found"
        next_action = (
            "No configured scam signals matched this text, but that is not a guarantee of safety. "
            "Always stay cautious and use official apps directly."
        )

    return {
        "input_kind": "message",
        "input_sha256": input_hash,
        "input_preview": preview,
        "input_length": len(cleaned),
        "score": score,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "reasons": top_reasons,
        "all_signals": sorted_signals,
        "combo_bonus_applied": combo_applied,
        "next_action": next_action,
        "score_note": _SCORE_NOTE,
        "safety_guarantee_note": _GREEN_NOTE,
        "disclaimer": (
            "Pasted text is treated strictly as untrusted data. No links are opened and no "
            "external services or AI APIs are contacted."
        ),
    }


def list_scoring_rules() -> list[dict[str, Any]]:
    """Expose documented rule definitions and caps for transparency."""
    rules = [
        {
            "rule_id": rule.rule_id,
            "category": rule.category,
            "weight": rule.weight,
            "max_triggers": 1,
            "description": rule.explanation,
        }
        for rule in _ACTIVE_RULES
    ]
    rules.extend(
        [
            {
                "rule_id": "suspicious_link",
                "category": "Suspicious link",
                "weight": 28,
                "max_triggers": 1,
                "description": "Plain-text URL/shortener/raw-IP/link-prompt detection (never fetched).",
            },
            {
                "rule_id": "impersonation_cue",
                "category": "Impersonation",
                "weight": 12,
                "max_triggers": 1,
                "description": "Only activates when paired with at least one pressure or demand signal.",
            },
            {
                "rule_id": "high_pressure_combo",
                "category": "Combined pressure",
                "weight": _HIGH_PRESSURE_COMBO_BONUS,
                "max_triggers": 1,
                "description": "Applied once when urgency, threat, and payment demand all appear together.",
            },
        ]
    )
    return rules
