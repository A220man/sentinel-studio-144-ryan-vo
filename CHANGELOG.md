# Changelog

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint
## [1.7.1] - 2026-11-29

### Added
- `format_findings_for_llm()` function in `backend/app/services/llm_agent.py` formats code review findings into LLM-prompt-friendly text
- `generate_advisory_explanation()` function in `backend/app/services/llm_agent.py` generates LLM-powered advisory explanations grounded in findings
- `LLMFinding` and `LLMFindingsSummary` models in `backend/app/schemas/llm.py` for findings input to chat completion
- `format_findings_for_llm_fallback()` in `backend/app/api/routes/llm.py` for formatting findings without AnalysisFinding dependency
- Opt-in advisory explanations in `/llm/chat-complete` endpoint - when findings are provided, the LLM generates grounded advisory text labeled as `advisory: true` and `grounded: true`
- Provider errors surfaced clearly via `LLMProviderError` in both adapter and route layers

### Changed
- Updated `chat_complete()` in `backend/app/api/routes/llm.py` to accept optional `findings` parameter
- Enhanced `LLMChatCompletionResponse` to reflect advisory/grounded status based on findings input

### Fixed
- Graceful error handling when LLM provider keys are invalid - `LLMProviderError` is raised with clear message

Partial code published for continued development. Known issues: STATUS.md.

## [1.6.1] - 2026-11-26

### Added
- LLM Agent review adapters: Anthropic, Gemini, and Ollama implementations in `backend/app/services/llm_agent.py`
- All four provider adapters (OpenAI, Anthropic, Gemini, Ollama) follow consistent `LLMAdapter` interface
- `LLMProviderError` for consistent error handling across providers
- `get_adapter()` factory function supporting all four providers

### Changed
- Updated `feature-plan.json` to mark `llm-agent-review` as `in_progress`
- Updated `PLAN.md` to reflect current feature status

### Fixed
- Completed the three previously-skeleton LLM adapter implementations
## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-10-23

### Added
- FastAPI backend with SQLite/SQLAlchemy persistence
- React + TypeScript + Vite frontend dashboard
- Keycloak OIDC authentication with PKCE, HttpOnly cookies, CSRF protection
- Role-based access control (viewer, operator, admin)
- Review CRUD API with pagination, filtering, search
- Finding management (create, update, severity categories)
- Export reviews to JSON, Markdown, and SARIF 2.1.0
- Docker Compose with backend, frontend, Keycloak, persistent volumes
- GitHub Actions CI workflow (backend tests, frontend build/test, Docker builds)
- Health and readiness endpoints
- Audit logging for all mutations

### Security
- JWT tokens with short expiry and rotating refresh tokens
- CSRF double-submit cookie pattern
- Secure HttpOnly SameSite=Lax cookies
- Input validation via Pydantic schemas

### Infrastructure
- Multi-stage Dockerfiles with non-root users
- Nginx reverse proxy for frontend with API proxying
- SQLite for development, PostgreSQL-ready configuration
- Alembic migrations for schema management

## [Unreleased]

### Added
- Review import from JSON files via API (`POST /reviews/import`)
- Import button with file picker in Dashboard UI
- Validation for imported JSON (required title field, valid JSON format)

### Planned
- Deterministic multi-language rule engine (NPE, SQLi, XSS, thread-safety)
- LLM Agent with OpenAI/Anthropic/Gemini/Ollama adapters
- PR diff parsing and hunk mapping
- CI/CD gate integration with quality thresholds
- Repository scan workflow with baseline comparison
- Real-time review progress via WebSockets
