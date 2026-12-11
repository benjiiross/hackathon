import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from live import EventMapper, agent_id  # noqa: E402


def test_agent_id():
    assert agent_id("Pricing Analyst") == "pricing"
    assert agent_id("Technical Fit") == "technical_fit"
    assert agent_id("Enforcer") == "enforcer"
    assert agent_id(None) == "coordinator"


def test_mapper():
    m = EventMapper()
    out = m.map(NS(type="session.thread_created", agent_name="Legal Counsel"))
    assert out == [{"type": "agent.spawned", "agent": "legal"}]
    out = m.map(NS(type="agent.thread_message_sent", to_agent_name="Legal Counsel", content=[NS(type="text", text="x" * 200)]))
    assert out[0]["type"] == "message.sent" and len(out[0]["summary"]) <= 140
    out = m.map(NS(type="agent.tool_use", name="read_file"))
    assert out == [{"type": "tool.used", "agent": "coordinator", "tool": "read_file"}]
