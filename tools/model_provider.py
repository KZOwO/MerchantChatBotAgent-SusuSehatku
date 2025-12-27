import os
import re
from typing import Optional, Dict, Any
from langchain_community.llms import Ollama
from langchain_openai import ChatOpenAI

# Gemini via LangChain is disabled because langchain-google-genai is removed.
try:
    from langchain_google_genai import ChatGoogleGenerativeAI  # type: ignore
except ImportError:
    ChatGoogleGenerativeAI = None


class ModelProvider:
    """Factory for creating LLM instances based on provider configuration."""

    OLLAMA = "ollama"
    GEMINI = "gemini"
    OPENAI = "openai"

    @staticmethod
    def build_ollama() -> Ollama:
        """Build Ollama LLM instance."""
        model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.3"))
        return Ollama(model=model, temperature=temperature)

    @staticmethod
    def build_gemini() -> ChatGoogleGenerativeAI:
        """Build Google Gemini LLM instance."""
        if ChatGoogleGenerativeAI is None:
            raise RuntimeError("Gemini provider disabled (langchain-google-genai not installed).")
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable required for Gemini")
        
        model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.3"))
        
        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            google_api_key=api_key,
        )

    @staticmethod
    def build_openai() -> ChatOpenAI:
        """Build OpenAI LLM instance."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable required for OpenAI")
        
        model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.3"))
        
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            openai_api_key=api_key,
        )

    @staticmethod
    def build(provider: str = None):
        """
        Build LLM instance based on provider name.
        Falls back to next available provider if primary fails (prefers OpenAI first).
        
        Args:
            provider: One of 'ollama', 'gemini', 'openai'. If None, uses MODEL_PROVIDER env var.
            
        Returns:
            LLM instance from the first available provider.
        """
        if provider is None:
            provider = os.getenv("MODEL_PROVIDER", ModelProvider.OLLAMA).lower()

        # Try primary provider first
        try:
            if provider == ModelProvider.OLLAMA:
                return ModelProvider.build_ollama()
            elif provider == ModelProvider.GEMINI:
                return ModelProvider.build_gemini()
            elif provider == ModelProvider.OPENAI:
                return ModelProvider.build_openai()
        except Exception as e:
            print(f"Warning: Failed to build {provider} model: {e}")
            # If the user explicitly chose OpenAI, don't silently fall back to Ollama.
            if provider == ModelProvider.OPENAI:
                raise

        # Fallback chain: prefer OpenAI, then Gemini, then Ollama
        fallback_order = [ModelProvider.OPENAI, ModelProvider.GEMINI, ModelProvider.OLLAMA]
        # If Gemini isn't available (package missing), skip it to avoid noisy warnings
        if ChatGoogleGenerativeAI is None and ModelProvider.GEMINI in fallback_order:
            fallback_order.remove(ModelProvider.GEMINI)
        if provider in fallback_order:
            fallback_order.remove(provider)

        for fallback in fallback_order:
            try:
                print(f"Trying fallback provider: {fallback}")
                if fallback == ModelProvider.OLLAMA:
                    return ModelProvider.build_ollama()
                elif fallback == ModelProvider.GEMINI:
                    return ModelProvider.build_gemini()
                elif fallback == ModelProvider.OPENAI:
                    return ModelProvider.build_openai()
            except Exception as e:
                print(f"Warning: Fallback {fallback} also failed: {e}")
                continue

        raise RuntimeError("All LLM providers failed. Check configuration and API keys.")

    @staticmethod
    def build_multi(providers: list = None) -> list:
        """
        Build multiple LLM instances for comparison/merging.
        
        Args:
            providers: List of provider names. If None, tries all available.
            
        Returns:
            List of (provider_name, llm_instance) tuples.
        """
        if providers is None:
            providers = [ModelProvider.OLLAMA, ModelProvider.OPENAI]
            if ChatGoogleGenerativeAI is not None:
                providers.insert(1, ModelProvider.GEMINI)

        instances = []
        for provider in providers:
            try:
                llm = ModelProvider.build(provider)
                instances.append((provider, llm))
            except Exception as e:
                print(f"Skipping {provider}: {e}")
                continue

        if not instances:
            raise RuntimeError("Could not build any LLM instances")

        return instances
