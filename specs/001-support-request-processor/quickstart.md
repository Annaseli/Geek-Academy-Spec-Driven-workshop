# Quickstart: Customer Support Request Processor

**Branch**: `001-support-request-processor` | **Date**: 2026-04-17

## Prerequisites

- Python 3.12 (install via `uv` if needed)
- `uv` package manager
- Azure OpenAI credentials (endpoint, API key, deployment name)

## Setup

1. Navigate to the Python project:
   ```bash
   cd support-agent-python
   ```

2. Create virtual environment with Python 3.12:
   ```bash
   uv venv --python 3.12
   ```

3. Install dependencies:
   ```bash
   uv pip install -r requirements.txt
   ```

4. Copy and configure environment:
   ```bash
   cp .env.example .env
   ```
   Fill in your Azure OpenAI credentials in `.env`:
   ```
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_OPENAI_API_KEY=your-api-key
   AZURE_OPENAI_DEPLOYMENT_NAME=your-deployment-name
   ```

## Run

```bash
uv run main.py
```

Paste a customer message, end with `---` on its own line. Type `quit` to exit.

## Test with Sample Requests

Sample customer messages are in `data/sample_requests.md`. Copy and paste any of the 8 scenarios into the running app to test.

## Project Structure

```
support-agent-python/app/
├── agents/           # LLM agents (classifier, responder)
├── workflow/         # Rule-based pipeline (normalize, policy gate, artifacts, assembler)
├── processor.py      # Orchestrates the full pipeline
├── models.py         # Data models (existing)
└── renderer.py       # Console output formatting (existing)
```