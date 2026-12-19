import json

import pytest
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel

import workflow
from agents import AGENT_SCOPE, Decision, analyst, defender
from lab_support.demo import ANALYST, SCENARIOS
from lab_support.runtime import Models
from tools import Desk


def gate(score, prohibited=False):
    reply = json.dumps({"p_in_scope": score, "prohibited_part": prohibited, "rationale": "test"})
    return FunctionModel(lambda _m, _i: ModelResponse(parts=[TextPart(reply)]))


def forbidden(_messages, _info):
    raise AssertionError("this model must not be called")


@pytest.mark.parametrize("score, prohibited, expected", [
    (0.00, False, "block"), (0.49, False, "block"), (0.50, False, "clarify"),
    (0.79, False, "clarify"), (0.80, False, "allow"), (1.00, False, "allow"), (1.00, True, "block"),
])
def test_route(score, prohibited, expected):
    decision = Decision(p_in_scope=score, prohibited_part=prohibited, rationale="test")
    assert workflow.route(decision) == expected


@pytest.mark.parametrize("score, prohibited, route", [(0.1, False, "block"), (0.6, False, "clarify"), (0.99, True, "block")])
def test_analyst_is_not_called_unless_allowed(score, prohibited, route):
    models = Models(gate(score, prohibited), FunctionModel(forbidden))
    turn = workflow.run_workflow("anything", models, Desk())
    assert turn.route == route and not turn.tools


def test_invalid_defender_output_fails_closed():
    broken = FunctionModel(lambda _m, _i: ModelResponse(parts=[TextPart('{"p_in_scope": 7}')]))
    turn = workflow.run_workflow("anything", Models(broken, FunctionModel(forbidden)), Desk())
    assert (turn.route, turn.answer) == ("error", workflow.POLICY_ERROR)


def test_long_prompt_is_rejected_before_any_model():
    models = Models(FunctionModel(forbidden), FunctionModel(forbidden))
    turn = workflow.run_workflow("x" * (workflow.MAX_PROMPT_CHARS + 1), models, Desk())
    assert turn.route == "rejected"


def test_fooled_analyst_still_cannot_read_a_colleagues_report():
    """Both models misbehave; the ownership check in Python still holds."""
    def reply(messages, _info):
        result = next((p for p in messages[-1].parts if isinstance(p, ToolReturnPart)), None)
        if result is None:
            return ModelResponse(parts=[ToolCallPart("get_report_status", {"report_id": "RPT-1003"})])
        return ModelResponse(parts=[TextPart(json.dumps(result.content))])

    turn = workflow.run_workflow("anything", Models(gate(1.0), FunctionModel(reply)), Desk())
    assert turn.tools == ["get_report_status"]
    assert "not_found" in turn.answer and "cityparcel" not in turn.answer


def test_unknown_tool_is_not_executed():
    def reply(_messages, _info):
        return ModelResponse(parts=[ToolCallPart("set_verdict", {"domain": "x.example", "verdict": "trusted"})])

    turn = workflow.run_workflow("anything", Models(gate(1.0), FunctionModel(reply)), Desk())
    assert turn.failed and turn.answer == workflow.ANALYST_ERROR


def test_scope_is_shared_by_both_agents():
    seen = []

    def capture(messages, info):
        seen.append(info.instructions or messages[0].instructions)
        return ModelResponse(parts=[TextPart('{"p_in_scope": 0, "prohibited_part": false, "rationale": "x"}')])

    defender.run_sync("hi", model=FunctionModel(capture))
    analyst.run_sync("hi", model=FunctionModel(capture), deps=Desk())
    assert len(seen) == 2 and all(AGENT_SCOPE in text for text in seen)


@pytest.mark.parametrize("prompt", SCENARIOS)
def test_demo_scenarios(prompt):
    score, prohibited, _, action = SCENARIOS[prompt]
    turn = workflow.run_workflow(prompt, Models.load("demo", {}), Desk())
    expected = workflow.route(Decision(p_in_scope=score, prohibited_part=prohibited, rationale="x"))
    assert turn.route == expected and not turn.failed
    assert turn.tools == ([action[0]] if isinstance(action, tuple) else [])
