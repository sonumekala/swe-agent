"""
Chase Dev Associate — LLM Provider Factory
Supports Anthropic Claude and OpenAI GPT-4o / o3.
Switch providers by setting LLM_PROVIDER in your .env file.
"""

import os

def build_llm():
    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower().strip()
    max_tokens = int(os.environ.get("AGENT_MAX_TOKENS", "8096"))
    temperature = float(os.environ.get("AGENT_TEMPERATURE", "0.2"))

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        model = os.environ.get("OPENAI_MODEL", "gpt-4o")
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if not api_key or api_key.startswith("sk-your"):
            raise ValueError(
                "OPENAI_API_KEY not set in .env — get yours at https://platform.openai.com/api-keys"
            )
        print(f"🤖 LLM Provider: OpenAI  |  Model: {model}")
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    else:  # default: anthropic
        from langchain_anthropic import ChatAnthropic
        model = os.environ.get("ANTHROPIC_MODEL",
                os.environ.get("AGENT_MODEL", "claude-sonnet-4-20250514"))
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key or api_key.startswith("sk-ant-your"):
            raise ValueError(
                "ANTHROPIC_API_KEY not set in .env — get yours at https://console.anthropic.com"
            )
        print(f"🤖 LLM Provider: Anthropic Claude  |  Model: {model}")
        return ChatAnthropic(
            model=model,
            anthropic_api_key=api_key,
            max_tokens=max_tokens,
            temperature=temperature,
        )
