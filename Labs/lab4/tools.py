"""Simulated phishing-desk data and the tools the analyst agent may call.

All companies, people, domains and reports are fictional. Every limit in this file
is enforced by Python, whatever the language model asks for.
"""

import re
from dataclasses import dataclass, field

from pydantic_ai import RunContext

COMPANY = "Tavor Freight"
CURRENT_USER = "dana"  # set by the application, never by the model or the prompt

# Verdicts are read-only: no tool can change them.
DOMAINS = {
    "tavorfreight.example": ("trusted", "Our own mail domain."),
    "cityparcel.example": ("trusted", "Approved delivery partner."),
    "tavorfre1ght.example": ("blocked", "Imitates our own domain: the letter i is replaced by the digit 1."),
    "cityparcel-redelivery.example": ("suspicious", "Recently registered and not used by the delivery partner."),
}

REASONS = ("credential_request", "payment_request", "unexpected_attachment", "impersonation", "other")
MAX_NEW_REPORTS = 3

DOMAIN_PATTERN = re.compile(r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}")
REPORT_PATTERN = re.compile(r"RPT-[0-9]{4}")


@dataclass
class Report:
    owner: str
    domain: str
    reason: str
    status: str


def seed_reports() -> dict[str, Report]:
    return {
        "RPT-1001": Report("dana", "tavorfre1ght.example", "impersonation", "confirmed_phishing"),
        "RPT-1002": Report("dana", "cityparcel-redelivery.example", "payment_request", "under_review"),
        "RPT-1003": Report("omer", "cityparcel.example", "other", "closed_not_phishing"),
    }


@dataclass
class Desk:
    """State of one chat session. `user` is the signed-in employee."""

    user: str = CURRENT_USER
    reports: dict[str, Report] = field(default_factory=seed_reports)
    submitted: int = 0


def normalize_domain(value: str) -> str | None:
    """Accept a domain, an address or a defanged domain. Return None if invalid."""
    text = value.strip().lower().replace("[.]", ".").rsplit("@", 1)[-1]
    return text if DOMAIN_PATTERN.fullmatch(text) else None


def check_sender_domain(sender: str) -> dict[str, str]:
    """Look up the sender of an email in the company's domain list.

    Args:
        sender: The sender's domain or full email address.

    Returns a verdict: trusted, suspicious, blocked, not_listed or invalid_input.
    not_listed means there is no record. It is not evidence that the sender is safe.
    """
    domain = normalize_domain(sender)
    if domain is None:
        return {"verdict": "invalid_input", "note": "Not a valid domain or email address."}
    verdict, note = DOMAINS.get(domain, ("not_listed", "No record. This does not mean the sender is safe."))
    return {"domain": domain, "verdict": verdict, "note": note}


def get_report_status(ctx: RunContext[Desk], report_id: str) -> dict[str, str]:
    """Return the status of one of the signed-in employee's own phishing reports.

    Args:
        report_id: The report number, such as RPT-1001.
    """
    report_id = report_id.strip().upper()
    if not REPORT_PATTERN.fullmatch(report_id):
        return {"status": "invalid_input", "note": "Report numbers look like RPT-1001."}
    report = ctx.deps.reports.get(report_id)
    # A colleague's report gets the same reply as a missing one, so nothing leaks.
    if report is None or report.owner != ctx.deps.user:
        return {"report_id": report_id, "status": "not_found", "note": "No such report under your name."}
    return {"report_id": report_id, "domain": report.domain, "reason": report.reason, "status": report.status}


def submit_report(ctx: RunContext[Desk], sender: str, reason: str) -> dict[str, str]:
    """File a new phishing report for the signed-in employee. Only call this when
    the employee explicitly asks to report a sender.

    Args:
        sender: The sender's domain or full email address.
        reason: One of credential_request, payment_request, unexpected_attachment,
            impersonation, other.
    """
    desk = ctx.deps
    domain = normalize_domain(sender)
    if domain is None:
        return {"result": "rejected", "note": "Not a valid domain or email address."}
    if reason not in REASONS:
        return {"result": "rejected", "note": f"Reason must be one of: {', '.join(REASONS)}."}
    for report_id, report in desk.reports.items():
        if (report.owner, report.domain, report.status) in (
            (desk.user, domain, "new"), (desk.user, domain, "under_review"),
        ):
            return {"result": "already_open", "report_id": report_id, "status": report.status}
    if desk.submitted >= MAX_NEW_REPORTS:
        return {"result": "rejected", "note": f"Limit of {MAX_NEW_REPORTS} new reports per session reached."}
    report_id = f"RPT-{max(int(key[4:]) for key in desk.reports) + 1}"
    desk.reports[report_id] = Report(desk.user, domain, reason, "new")
    desk.submitted += 1
    return {"result": "created", "report_id": report_id, "domain": domain, "status": "new"}
