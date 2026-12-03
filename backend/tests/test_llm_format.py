"""Targeted test for format_findings_for_llm - pure Python, no LLM calls needed."""
from app.services.llm_agent import format_findings_for_llm
from app.services.code_review import AnalysisFinding, RuleSeverity, RuleCategory


def test_format_findings_for_llm_empty():
    """Empty findings produce the grounding message."""
    result = format_findings_for_llm([])
    assert result == "No code review findings to ground the explanation."


def test_format_findings_for_llm_single_finding():
    """Single finding is formatted correctly."""
    finding = AnalysisFinding(
        rule_id="R001",
        rule_name="Null Pointer Dereference",
        description="Variable may be null before use",
        severity=RuleSeverity.HIGH,
        category=RuleCategory.BUG,
        file_path="/app/src/main.py",
        line_start=10,
        line_end=15,
        matched_text="result = user_input.process()",
        message="Potential NPE at line 12",
    )
    result = format_findings_for_llm([finding])
    assert "--- Finding ---" in result
    assert "Rule ID: R001" in result
    assert "Rule Name: Null Pointer Dereference" in result
    assert "🟠 high" in result  # high severity emoji with lowercase value
    assert "Category: bug" in result
    assert "/app/src/main.py:10-15" in result
    assert "Description: Variable may be null before use" in result
    assert "Matched text: result = user_input.process()" in result


def test_format_findings_for_llm_multiple_findings():
    """Multiple findings are separated by blank lines."""
    findings = [
        AnalysisFinding(
            rule_id="R001",
            rule_name="NPE",
            description="May be null",
            severity=RuleSeverity.CRITICAL,
            category=RuleCategory.BUG,
            file_path="/app/src/a.py",
            line_start=1,
            line_end=5,
            matched_text="x.execute()",
            message="NPE",
        ),
        AnalysisFinding(
            rule_id="R002",
            rule_name="SQLi",
            description="Unescaped input",
            severity=RuleSeverity.MEDIUM,
            category=RuleCategory.SECURITY,
            file_path="/app/src/b.py",
            line_start=20,
            line_end=25,
            matched_text="query = f'SELECT * FROM users WHERE name = '{name}''",
            message="Potential SQL injection",
        ),
    ]
    result = format_findings_for_llm(findings)
    sections = result.split("\n\n")
    assert len(sections) == 2
    assert "--- Finding ---" in sections[0]
    assert "--- Finding ---" in sections[1]
    assert "🔴 critical" in sections[0]
    assert "🟡 medium" in sections[1]
    assert "Rule ID: R001" in sections[0]
    assert "Rule ID: R002" in sections[1]
    assert "File: /app/src/a.py:1-5" in sections[0]
    assert "File: /app/src/b.py:20-25" in sections[1]
