"""Tests the approval logic with a fake model and a fake person, so no Ollama and no internet are needed."""
from types import SimpleNamespace as NS

import agent
from agent import DENIED, run_agent, run_tool


def call(name, **args):
    return NS(function=NS(name=name, arguments=args))


def reply(content=None, calls=None):
    return NS(message=NS(content=content, tool_calls=calls or []))


def fake_model(*replies):
    it = iter(replies)
    return lambda **kw: next(it)


def test_safe_tool_runs_without_asking(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "get_weather", lambda city: f"{city}: 27 C")
    asked = []
    assert run_tool("get_weather", {"city": "Pune"}, lambda n, a: asked.append(n)) == "Pune: 27 C"
    assert asked == []


def test_risky_tool_runs_when_person_says_yes(monkeypatch):
    sent = []
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: sent.append(kw) or "Email sent.")
    assert run_tool("send_email", {"to": "a@b.com"}, lambda n, a: True) == "Email sent."
    assert sent == [{"to": "a@b.com"}]


def test_risky_tool_does_not_run_when_person_says_no(monkeypatch):
    sent = []
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: sent.append(kw) or "Email sent.")
    assert run_tool("send_email", {"to": "a@b.com"}, lambda n, a: False) == DENIED
    assert sent == []


def test_person_sees_the_exact_arguments(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: "ok")
    seen = []
    run_tool("send_email", {"to": "a@b.com", "subject": "S"}, lambda n, a: seen.append((n, a)) or True)
    assert seen == [("send_email", {"to": "a@b.com", "subject": "S"})]


def test_unknown_tool_is_reported():
    assert run_tool("delete_everything", {}, lambda n, a: True) == "Unknown tool: delete_everything"


def test_denied_result_goes_back_to_the_model(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: "Email sent.")
    seen = []
    def chat_fn(**kw):
        seen.append(list(kw["messages"]))
        return replies.pop(0)
    replies = [reply(calls=[call("send_email", to="a@b.com", subject="S", body="B")]), reply("I did not send it.")]
    assert run_agent("task", chat_fn=chat_fn, ask_fn=lambda n, a: False, log=lambda s: None) == "I did not send it."
    assert seen[1][-1] == {"role": "tool", "tool_name": "send_email", "content": DENIED}


def test_full_run_weather_then_email_with_yes(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "get_weather", lambda city: f"{city}: 27 C")
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: "Email sent to a@b.com.")
    chat_fn = fake_model(
        reply(calls=[call("get_weather", city="Pune")]),
        reply(calls=[call("send_email", to="a@b.com", subject="Pune", body="27 C")]),
        reply("Sent."),
    )
    asked = []
    out = run_agent("task", chat_fn=chat_fn, ask_fn=lambda n, a: asked.append(n) or True, log=lambda s: None)
    assert out == "Sent." and asked == ["send_email"]


def test_runaway_loop_stops():
    chat_fn = lambda **kw: reply(calls=[call("get_weather", city="x")])
    assert run_agent("t", chat_fn=chat_fn, ask_fn=lambda n, a: True, log=lambda s: None) == "Stopped: too many tool calls."


def test_wrong_arguments_do_not_crash_the_agent(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "get_weather", lambda city: "x")
    assert run_tool("get_weather", {"town": "Pune"}, lambda n, a: True).startswith("The tool failed")


def test_wrong_arguments_are_checked_after_approval_not_before(monkeypatch):
    asked = []
    run_tool("send_email", {"to": "a@b.com"}, lambda n, a: asked.append(n) or False)   # missing subject, body
    assert asked == ["send_email"]


def test_two_risky_calls_in_one_reply_each_ask(monkeypatch):
    monkeypatch.setitem(agent.AVAILABLE, "send_email", lambda **kw: "sent")
    chat_fn = fake_model(
        reply(calls=[call("send_email", to="a@b.com", subject="S", body="B"), call("send_email", to="c@d.com", subject="S", body="B")]),
        reply("done"),
    )
    asked = []
    run_agent("t", chat_fn=chat_fn, ask_fn=lambda n, a: asked.append(a["to"]) or True, log=lambda s: None)
    assert asked == ["a@b.com", "c@d.com"]


def test_ask_person_yes_variants_and_everything_else_is_no(monkeypatch, capsys):
    for typed, expected in [("y", True), (" YES ", True), ("n", False), ("", False), ("yep", False), ("ok", False)]:
        monkeypatch.setattr("builtins.input", lambda prompt, t=typed: t)
        assert agent.ask_person("send_email", {"to": "a@b.com"}) is expected
    assert "to: a@b.com" in capsys.readouterr().out   # the person is shown the arguments


def test_ask_person_without_keyboard_is_no(monkeypatch):
    def closed(prompt): raise EOFError
    monkeypatch.setattr("builtins.input", closed)
    assert agent.ask_person("send_email", {}) is False
