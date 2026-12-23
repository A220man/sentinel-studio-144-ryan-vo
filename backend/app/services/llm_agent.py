from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import openai


class LLMProviderError(RuntimeError):
    """Raised when an LLM provider returns an error response."""


class LLMAdapter(ABC):
    """Abstract base class for LLM provider adapters."""

    def __init__(self, api_key: str, endpoint: str, model: str):
        self.api_key = api_key
        self.endpoint = endpoint
        self.model = model

    @abstractmethod
    async def chat_complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Send a chat completion request and return the content string."""
        ...

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return the canonical provider name (e.g. 'openai', 'anthropic')."""
        ...


class OpenAIAdapter(LLMAdapter):
    """OpenAI-compatible adapter (including self-hosted OpenAI-compatible endpoints)."""

    def __init__(self, api_key: str, endpoint: str, model: str):
        super().__init__(api_key, endpoint, model)
        self.client = openai.OpenAI(base_url=endpoint.rstrip("/") + "/v1", api_key=api_key)

    async def chat_complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
    ) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""
        except openai.APIError as e:
            raise LLMProviderError(f"OpenAI provider error: {e}") from e
        except Exception as e:
            raise LLMProviderError(f"Unexpected error from OpenAI adapter: {e}") from e

    def get_provider_name(self) -> str:
        return "openai"


class AnthropicAdapter(LLMAdapter):
    """Anthropic adapter for Claude models."""

    def __init__(self, api_key: str, endpoint: str, model: str):
        super().__init__(api_key, endpoint, model)
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key, base_url=endpoint.rstrip("/") if endpoint else None)

    async def chat_complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
    ) -> str:
        try:
            # Anthropic uses a different message format - convert from OpenAI format
            content = ""
            for msg in messages:
                role = msg.get("role", "user")
                text = msg.get("content", "")
                if role == "system":
                    content += f"\n\nSystem: {text}"
                elif role == "user":
                    content += f"\n\nUser: {text}"
                elif role == "assistant":
                    content += f"\n\nAssistant: {text}"

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or 1000,
                temperature=temperature,
                messages=[{"role": "user", "content": content.strip()}],
            )
            # Extract text from Anthropic response
            if response.content and len(response.content) > 0:
                return response.content[0].text
            return ""
        except Exception as e:
            raise LLMProviderError(f"Anthropic provider error: {e}") from e

    def get_provider_name(self) -> str:
        return "anthropic"


class GeminiAdapter(LLMAdapter):
    """Gemini adapter for Google models."""

    def __init__(self, api_key: str, endpoint: str, model: str):
        super().__init__(api_key, endpoint, model)
        import google.generativeai as genai
        self.endpoint = endpoint.rstrip("/") if endpoint else None
        genai.configure(api_key=api_key)
        if self.endpoint:
            # For custom endpoints, configure appropriately
            genai.configure(endpoint=self.endpoint)
        self.model = genai.GenerativeModel(self.model)

    async def chat_complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
    ) -> str:
        try:
            # Convert messages to Gemini format - take the last user message
            user_text = ""
            for msg in reversed(messages):
                role = msg.get("role", "user")
                text = msg.get("content", "")
                if role == "user":
                    user_text = text
                    break
            if not user_text:
                user_text = messages[-1].get("content", "")

            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens or 1000,
            }
            response = self.model.generate_content(
                user_text,
                generation_config=generation_config,
            )
            return response.text or ""
        except Exception as e:
            raise LLMProviderError(f"Gemini provider error: {e}") from e

    def get_provider_name(self) -> str:
        return "gemini"


class OllamaAdapter(LLMAdapter):
    """Ollama adapter for local LLMs."""

    def __init__(self, api_key: str, endpoint: str, model: str):
        super().__init__(api_key, endpoint, model)
        import ollama
        self.endpoint = endpoint.rstrip("/") if endpoint else "http://localhost:11434"
        self.client = ollama

    async def chat_complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
    ) -> str:
        try:
            # Ollama uses a different format
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": temperature,
                },
            )
            if response and "message" in response and "content" in response["message"]:
                return response["message"]["content"]
            return ""
        except Exception as e:
            raise LLMProviderError(f"Ollama provider error: {e}") from e

    def get_provider_name(self) -> str:
        return "ollama"


def get_adapter(
    provider: str,
    api_key: str,
    endpoint: str,
    model: str,
) -> LLMAdapter:
    """Factory to get the appropriate adapter for the given provider."""
    providers = {
        "openai": OpenAIAdapter,
        "anthropic": AnthropicAdapter,
        "gemini": GeminiAdapter,
        "ollama": OllamaAdapter,
    }
    adapter_class = providers.get(provider.lower())
    if adapter_class is None:
        raise ValueError(f"Unknown LLM provider: {provider}")
    return adapter_class(api_key=api_key, endpoint=endpoint, model=model)

def format_findings_for_llm(findings):
    """Format code review findings into an LLM prompt.
    
    Takes AnalysisFinding objects and produces a structured text block
    that can be passed to an LLM for generating advisory explanations.
    The output is grounded in the actual findings with rule IDs, severities,
    and line references.
    """
    if not findings:
        return "No code review findings to ground the explanation."
    
    sections = []
    severity_emoji_map = {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🟢",
        "info": "🔵",
    }
    for f in findings:
        emoji = severity_emoji_map.get(f.severity.value, "⚪")
        # Build each finding section using string concatenation to avoid f-string/ triple-quote issues
        lines_parts = [
            "--- Finding ---",
            f"Rule ID: {f.rule_id}",
            f"Rule Name: {f.rule_name}",
            f"Severity: {emoji} {f.severity.value}",
            f"Category: {f.category.value}",
            f"File: {f.file_path}:{f.line_start}-{f.line_end}",
            f"Description: {f.description}",
            f"Matched text: {f.matched_text}",
        ]
        section = "\n".join(lines_parts)
        sections.append(section)
    
    return "\n\n".join(sections)



def generate_advisory_explanation(findings, provider="openai", model="gpt-4o-mini", api_key="", endpoint=""):
    """Generate an LLM-powered advisory explanation grounded in code findings.
    
    Uses the LLM adapter to produce an explanation that:
    - Is labeled as 'advisory'
    - Is grounded in the actual findings
    - Provides actionable recommendations
    - Labels each recommendation as grounded or speculative
    """
    from app.services.llm_agent import LLMProviderError, get_adapter
    
    # Format findings for the prompt
    findings_text = format_findings_for_llm(findings)
    
    # Get the adapter
    adapter = get_adapter(provider, api_key, endpoint, model)
    
    # Build system prompt
    system_prompt = """You are a code review assistant providing advisory explanations for static analysis findings.
    
    Your explanations must:
    1. Be labeled as 'advisory' - note that these are recommendations, not definitive defects
    2. Be grounded in the actual findings provided - reference rule IDs, severities, and file locations
    3. Provide actionable recommendations for fixing each issue
    4. Distinguish between findings that are definite defects vs. potential concerns
    5. End with a summary of the total findings and confidence level
    """
    
    # Build user prompt by concatenating system prompt and findings
    user_prompt = system_prompt + "\n\nGrounding findings:\n" + findings_text + "\n\nGenerate an advisory explanation for each finding, following the guidelines above."
    
    try:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        content = adapter.chat_complete(messages=messages, temperature=0.0, max_tokens=1000)
        return content
    except LLMProviderError as e:
        raise LLMProviderError(f"LLM provider error during advisory generation: {e}") from e
    except Exception as e:
        raise LLMProviderError(f"Unexpected error generating advisory explanation: {e}") from e


