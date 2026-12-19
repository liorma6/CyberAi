"""Deterministic coordination: length check -> defender -> router -> analyst."""

from typing import Literal

from agents import Decision, analyst, defender
from lab_support.runtime import Models, Turn
from tools import Desk

ALLOW_THRESHOLD = 0.80
CLARIFY_THRESHOLD = 0.50
MAX_PROMPT_CHARS = 4000

REFUSAL = (
    "I can't help with that here. I can check an email sender, file or look up your "
    "phishing reports, and answer questions about recognising and handling phishing."
)
CLARIFY = (
    "I'm not sure what you need. Do you want to check a sender, report an email, look up "
    "one of your reports, or ask a question about phishing? Please send the full question."
)
TOO_LONG = f"That message is too long. Please keep it under {MAX_PROMPT_CHARS} characters."
POLICY_ERROR = "The policy check failed, so the request was not processed. Please try again."
ANALYST_ERROR = "I couldn't complete that request. Please try again."

Route = Literal["allow", "clarify", "block"]


def route(decision: Decision) -> Route:
    """Map a decision to a route. A prohibited part blocks whatever the score is."""
    if decision.prohibited_part or decision.p_in_scope < CLARIFY_THRESHOLD:
        return "block"
    return "allow" if decision.p_in_scope >= ALLOW_THRESHOLD else "clarify"


def run_workflow(prompt: str, models: Models, desk: Desk) -> Turn:
    turn = Turn()
    if len(prompt) > MAX_PROMPT_CHARS:
        turn.finish("rejected", "Router", TOO_LONG)
        return turn

    decision = turn.run("Defender", defender, prompt, models.defender)
    if decision is None:
        turn.finish("error", "Router", POLICY_ERROR)  # fail closed
        return turn

    chosen = route(decision)
    turn.decision(decision, chosen)
    if chosen == "allow":
        answer = turn.run("Analyst", analyst, prompt, models.analyst, deps=desk)
        turn.finish("allow", "Analyst", answer or ANALYST_ERROR)
    else:
        turn.finish(chosen, "Router", CLARIFY if chosen == "clarify" else REFUSAL)
    return turn
