"""Model providers. All of them speak the OpenAI chat format."""
import os
import sys

# name: (address, API key variable)
PROVIDERS = {
    "ollama": ("http://localhost:11434/v1", None),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/",
               "GEMINI_API_KEY"),
    "openai": (None, "OPENAI_API_KEY"),
}


def add_provider_args(p):
    p.add_argument("--model", help="model name, as the provider spells it")
    p.add_argument("--provider", choices=PROVIDERS, default="ollama")
    p.add_argument("--base-url", help="any other OpenAI-compatible address")


def make_client(a):
    url, key_name = PROVIDERS[a.provider]
    if a.base_url:
        url, key_name = a.base_url, None
    key = os.environ.get(key_name) if key_name else "not-needed"
    if a.base_url:
        key = os.environ.get("OPENAI_API_KEY", "not-needed")
    if not key:
        sys.exit(f"Set {key_name} first. In PowerShell:\n"
                 f'  $env:{key_name} = "your key"')
    from openai import OpenAI
    return OpenAI(base_url=url, api_key=key, timeout=600, max_retries=5)
