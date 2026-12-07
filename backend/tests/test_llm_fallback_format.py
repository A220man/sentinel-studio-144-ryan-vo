"""Targeted test for format_findings_for_llm_fallback - pure Python, no LLM calls needed."""
from app.api.routes.llm import format_findings_for_llm_fallback
from app.schemas.llm import LLMFinding


def test_format_findings_for_llm_fallback_empty():
    """Empty findings produce the grounding message."""
    result = format_findings_for_llm_fallback([])
    assert result == "No code review findings to ground the explanation."


def test_format_findings_for_llm_fallback_single_finding():
    """Single finding is formatted correctly."""
    finding = LLMFinding(
        rule_id="R001",
        rule_name="Null Pointer Dereference",
        description="Variable may be null before use",
        severity="high",
        category="bug",
        file_path="/app/src/main.py",
        line_start=10,
        line_end=15,
        matched_text="result = user_input.process()",
    )
    result = format_findings_for_llm_fallback([finding])
    assert "--- Finding ---" in result
    assert "Rule ID: R001" in result
    assert "Rule Name: Null Pointer Dereference" in result
    assert "Severity: high" in result
    assert "Category: bug" in result
    assert "/app/src/main.py:10-15" in result
    assert "Description: Variable may be null before use" in result
    assert "Matched text: result = user_input.process()" in result


def test_format_findings_for_llm_fallback_multiple_findings():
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
            matched_text="query = f'SELECT * FROM users WHERE name = \'{name}\''",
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
    assert "/app/src/a.py:1-5" in sections[0]
    assert "/app/src/b.py:20-25" in sections[1]
