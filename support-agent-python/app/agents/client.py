import os
import pathlib

from agent_framework.openai import OpenAIChatCompletionClient


# --- Azure OpenAI (original workshop setup) ---
# Uncomment this function and comment out the GitHub Models version below
# to switch back to Azure OpenAI.
#
# def create_llm_client() -> OpenAIChatCompletionClient:
#     endpoint = _require_env("AZURE_OPENAI_ENDPOINT")
#     api_key = _require_env("AZURE_OPENAI_API_KEY")
#     deployment_name = _require_env("AZURE_OPENAI_DEPLOYMENT_NAME")
#
#     return OpenAIChatCompletionClient(
#         model=deployment_name,
#         azure_endpoint=endpoint,
#         api_key=api_key,
#     )


# --- GitHub Models (OpenAI-compatible API) ---
def create_llm_client() -> OpenAIChatCompletionClient:
    api_key = _require_env("GITHUB_TOKEN")
    model = os.getenv("GITHUB_MODEL", "gpt-4o-mini")

    return OpenAIChatCompletionClient(
        model=model,
        base_url="https://models.inference.ai.azure.com",
        api_key=api_key,
    )


def load_handbook() -> str:
    handbook_path = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "support_handbook.md"
    return handbook_path.read_text(encoding="utf-8")


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value or not value.strip():
        raise RuntimeError(f"Missing environment variable {name}. Add it to .env.")
    return value