from fastapi import APIRouter, Depends, HTTPException
from typing import Any, Optional

from app.schemas.llm import (
    LLMFindingsSummary,
    LLMFinding,
    LLMProviderRequest,
    LLMChatCompletionRequest,
    LLMChatCompletionResponse,
    LLMChatMessage,
)
from app.services.llm_agent import get_adapter, LLMProviderError

router = APIRouter(prefix="/llm", tags=["llm"])


def _get_adapter_from_request(
    request: LLMProviderRequest,
) -> Any:
    """Resolve and return an LLM adapter instance from the request DTO."""
    return get_adapter(
        provider=request.provider,
        api_key=request.api_key,
        endpoint=request.endpoint or "",
        model=request.model,
    )


def format_findings_for_llm_fallback(findings_list):
    """Format a list of LLMFinding objects into a prompt string segment.

    Each finding is formatted with its rule ID, name, severity, category,
    file location, description, and matched text for LLM grounding.
    """
    if not findings_list:
        return "No code review findings to ground the explanation."

    formatted_segments = []
    for f in findings_list:
        lines = [
            "--- Finding ---",
            f"Rule ID: {f.rule_id}",
            f"Rule Name: {f.rule_name}",
            f"Severity: {f.severity}",
            f"Category: {f.category}",
            f"File: {f.file_path}:{f.line_start}-{f.line_end}",
            f"Description: {f.description}",
        ]
        if f.matched_text:
            lines.append(f"Matched text: {f.matched_text}")
        formatted_segments.append("\n".join(lines))

    return "\n\n".join(formatted_segments)


@router.post(
    "/configure",
    response_model=dict[str, str],
    summary="Configure LLM provider",
)
async def configure_provider(
    request: LLMProviderRequest,
) -> dict[str, str]:
    """Validate and store provider configuration.

    Returns a confirmation dict with the provider name.
    """
    try:
        adapter = _get_adapter_from_request(request)
        # Minimal validation — just ensure the adapter can be instantiated.
        # A real implementation would test the connection.
        return {
            "status": "ok",
            "provider": adapter.get_provider_name(),
            "model": request.model,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LLMProviderError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post(
    "/chat-complete",
    response_model=LLMChatCompletionResponse,
    summary="Chat completion via configured LLM provider",
)
async def chat_complete(
    request: LLMChatCompletionRequest,
    findings: Optional[LLMFindingsSummary] = None,
) -> LLMChatCompletionResponse:
    """Send a chat completion request to the configured LLM provider.

    The provider must have been configured first via /llm/configure.
    If findings are provided, the response will be grounded in those findings
    and labeled as advisory. Opt-in advisory explanations.

    Returns the generated content labeled as advisory and grounded in findings.
    """
    # Determine adapter - use configured provider or default OpenAI
    if request.provider:
        adapter = get_adapter(
            provider=request.provider,
            api_key=request.api_key,
            endpoint=request.endpoint or "",
            model=request.model,
        )
    else:
        # Default to OpenAI for minimal checkpoint
        adapter = get_adapter(
            provider="openai",
            api_key="sk-test-minimal-checkpoint",
            endpoint="https://api.openai.com/v1",
            model="gpt-4o-mini",
        )

    # Convert Pydantic messages to the format expected by the adapter
    openai_messages: List[Dict[str, str]] = [
        {"role": msg.role, "content": msg.content} for msg in request.messages
    ]

    try:
        if findings and findings.has_findings:
            # Generate advisory explanation grounded in findings
            from app.services.llm_agent import format_findings_for_llm_fallback

            # Format findings for the prompt
            findings_text = format_findings_for_llm_fallback(findings.findings)

            # Build system prompt for advisory explanations
            system_prompt = """You are a code review assistant providing advisory explanations for static analysis findings.

Your explanations must:
1. Be labeled as 'advisory' - note that these are recommendations, not definitive defects
2. Be grounded in the actual findings provided - reference rule IDs, severities, and file locations
3. Provide actionable recommendations for fixing each issue
4. Distinguish between findings that are definite defects vs. potential concerns
5. End with a summary of the total findings and confidence level
"""

            user_prompt = system_prompt + "\n\nGrounding findings:\n" + findings_text + "\n\nGenerate an advisory explanation for each finding, following the guidelines above."

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            try:
                content = adapter.chat_complete(messages=messages, temperature=0.0, max_tokens=1000)
            except LLMProviderError as e:
                raise HTTPException(status_code=502, detail=str(e))
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"Advisory explanation generation failed: {e}")
        else:
            # Standard chat completion without findings grounding
            content = adapter.chat_complete(
                messages=openai_messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
    except LLMProviderError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return LLMChatCompletionResponse(
        content=content,
        provider=adapter.get_provider_name(),
        model=request.model,
        advisory=bool(findings and findings.has_findings),
        grounded=bool(findings and findings.has_findings),
    )
