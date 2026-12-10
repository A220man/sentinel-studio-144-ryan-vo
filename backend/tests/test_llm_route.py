"""Targeted test for LLM agent review chat_complete endpoint with findings grounding.

Tests the core logic: the chat_complete endpoint accepts a wrapped body
and correctly sets advisory/grounded flags based on findings presence.
"""
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

from app.schemas.llm import (
    LLMChatCompletionRequest,
    LLMChatCompletionResponse,
    LLMFindingsSummary,
    LLMFinding,
)
from app.api.routes.llm import format_findings_for_llm_fallback


def _make_chat_request(messages, model="gpt-4o-mini", provider="openai"):
    """Helper to create the wrapped request body expected by the endpoint."""
    return {
        "request": {
            "messages": messages,
            "model": model,
            "provider": provider,
        }
    }


def test_chat_complete_with_findings_sets_advisory_and_grounded():
    """When findings are provided, chat_complete should set advisory=True, grounded=True."""
    from app.main import create_app

    # Create findings summary
    findings = LLMFindingsSummary(
        has_findings=True,
        findings=[
            LLMFinding(
                rule_id="R001",
                rule_name="Null Pointer Dereference",
                description="Variable may be null before use",
                severity="high",
                category="bug",
                file_path="/app/src/main.py",
                line_start=10,
                line_end=15,
                matched_text="result = user_input.process()",
            ),
        ],
    )

    app = create_app()

    with patch("app.api.routes.llm.get_adapter") as mock_get_adapter:
        mock_adapter = AsyncMock()
        # Return a string directly, not a coroutine
        mock_adapter.chat_complete.return_value = (
            "Advisory explanation: Ensure variable is checked for null before use."
        )
        mock_get_adapter.return_value = mock_adapter

        app.dependency_overrides = {
            "app.api.routes.llm.get_adapter": mock_get_adapter
        }
        client = TestClient(app)

        # Use the wrapped body format expected by the endpoint
        request_body = {
            "request": {
                "messages": [{"role": "user", "content": "Review this code"}],
                "model": "gpt-4o-mini",
                "provider": "openai",
            },
            "findings": findings.model_dump(),
        }

        response = client.post("/llm/chat-complete", json=request_body)

    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    assert data.get("advisory") is True, (
        f"Expected advisory=True when findings provided, got {data.get('advisory')}"
    )
    assert data.get("grounded") is True, (
        f"Expected grounded=True when findings provided, got {data.get('grounded')}"
    )
    assert isinstance(data.get("content"), str)
    assert len(data.get("content", "")) > 0
    assert data.get("provider") == "openai"
    assert data.get("model") == "gpt-4o-mini"


def test_chat_complete_without_findings_no_advisory_flags():
    """When no findings are provided, chat_complete should set advisory=False, grounded=False."""
    from app.main import create_app

    app = create_app()

    with patch("app.api.routes.llm.get_adapter") as mock_get_adapter:
        mock_adapter = AsyncMock()
        # Return a string directly, not a coroutine
        mock_adapter.chat_complete.return_value = "I'm doing well, thank you for asking!"
        mock_get_adapter.return_value = mock_adapter

        app.dependency_overrides = {
            "app.api.routes.llm.get_adapter": mock_get_adapter
        }
        client = TestClient(app)

        # Use the wrapped body format without findings
        request_body = {
            "request": {
                "messages": [{"role": "user", "content": "Hello, how are you?"}],
                "model": "gpt-4o-mini",
                "provider": "openai",
            }
            # No "findings" key
        }

        response = client.post("/llm/chat-complete", json=request_body)

    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    assert data.get("advisory") is False, (
        f"Expected advisory=False without findings, got {data.get('advisory')}"
    )
    assert data.get("grounded") is False, (
        f"Expected grounded=False without findings, got {data.get('grounded')}"
    )
    assert data.get("content") == "I'm doing well, thank you for asking!"
    assert data.get("provider") == "openai"
    assert data.get("model") == "gpt-4o-mini"


def test_format_findings_for_llm_fallback_basic():
    """format_findings_for_llm_fallback produces correct structured output."""
    findings = [
        LLMFinding(
            rule_id="R001",
            rule_name="Null Pointer Dereference",
            description="Variable may be null before use",
            severity="high",
            category="bug",
            file_path="/app/src/main.py",
            line_start=10,
            line_end=15,
            matched_text="result = user_input.process()",
        ),
    ]
    result = format_findings_for_llm_fallback(findings)
    assert "--- Finding ---" in result
    assert "Rule ID: R001" in result
    assert "Rule Name: Null Pointer Dereference" in result
    assert "Severity: high" in result
    assert "Category: bug" in result
    assert "/app/src/main.py:10-15" in result
    assert "Description: Variable may be null before use" in result
    assert "Matched text: result = user_input.process()" in result


def test_format_findings_for_llm_fallback_multiple():
    """Multiple findings are separated by blank lines."""
    findings = [
        LLMFinding(
            rule_id="R001",
            rule_name="NPE",
            description="May be null",
            severity="critical",
            category="bug",
            file_path="/app/src/a.py",
            line_start=1,
            line_end=5,
            matched_text="x.execute()",
        ),
        LLMFinding(
            rule_id="R002",
            rule_name="SQLi",
            description="Unescaped input",
            severity="medium",
            category="security",
            file_path="/app/src/b.py",
            line_start=20,
            line_end=25,
            matched_text="query = f'SELECT * FROM users WHERE name = \\'{name}\\''",
        ),
    ]
    result = format_findings_for_llm_fallback(findings)
    sections = result.split("\n\n")
    assert len(sections) == 2
    assert "--- Finding ---" in sections[0]
    assert "--- Finding ---" in sections[1]
    assert "Severity: critical" in sections[0]
    assert "Severity: medium" in sections[1]
    assert "Rule ID: R001" in sections[0]
    assert "Rule ID: R002" in sections[1]
