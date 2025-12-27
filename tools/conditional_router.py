import os
import re
from typing import Optional, Dict, Any, List

try:
	from tools.model_provider import ChatGoogleGenerativeAI, ModelProvider  # type: ignore
	_HAS_GEMINI = ChatGoogleGenerativeAI is not None
except Exception:
	# Safe fallback if model_provider isn't available when imported in isolation
	_HAS_GEMINI = False
	ModelProvider = None  # type: ignore

class ConditionalRouter:
    """Advanced routing logic based on message characteristics."""

    @staticmethod
    def detect_language(text: str) -> str:
        """
        Detect language of input text (simple heuristic).
        
        Returns:
            Language code: 'id' (Indonesian), 'en' (English), 'other'
        """
        text_lower = text.lower()
        
        # Indonesian indicators
        indonesian_words = ["halo", "apa", "saya", "mau", "bisa", "terima", "kasih", "yang", "ini"]
        indonesian_count = sum(1 for word in indonesian_words if word in text_lower)
        
        # English indicators
        english_words = ["hello", "what", "can", "please", "thank", "you", "the", "this", "order"]
        english_count = sum(1 for word in english_words if word in text_lower)
        
        if indonesian_count > english_count:
            return "id"
        elif english_count > 0:
            return "en"
        return "other"

    @staticmethod
    def assess_complexity(text: str) -> str:
        """
        Assess message complexity for model selection.
        
        Returns:
            Complexity level: 'simple', 'medium', 'complex'
        """
        # Count words
        word_count = len(text.split())
        
        # Count sentences
        sentence_count = len(re.split(r"[.!?]+", text))
        
        # Check for technical terms, numbers, etc.
        has_numbers = bool(re.search(r"\d+", text))
        has_special = bool(re.search(r"[#@$%^&*]", text))
        
        # Simple: short, single sentence, no special chars
        if word_count < 10 and sentence_count <= 1 and not has_special:
            return "simple"
        
        # Complex: long, multiple sentences, or special content
        if word_count > 30 or sentence_count > 3 or has_special:
            return "complex"
        
        return "medium"

    @staticmethod
    def select_model_for_task(
        task_type: str,
        language: str,
        complexity: str,
        available_models: List[str] = None,
    ) -> str:
        """
        Select optimal model based on task characteristics.
        
        Args:
            task_type: One of 'promotion', 'order', 'status'
            language: Language code ('id', 'en', 'other')
            complexity: Complexity level ('simple', 'medium', 'complex')
            available_models: List of available model providers
            
        Returns:
            Recommended model provider name
        """
        if available_models is None:
            # Build an ordered list starting with the configured provider, then others.
            env_provider = os.getenv("MODEL_PROVIDER", "openai").lower()
            ordered = [env_provider, "openai", "gemini", "ollama"]
            # Skip Gemini if the client isn't installed
            if not _HAS_GEMINI:
                ordered = [m for m in ordered if m != "gemini"]
            # Deduplicate while preserving order
            seen = set()
            available_models = []
            for m in ordered:
                if m not in seen:
                    available_models.append(m)
                    seen.add(m)

        # Default to the first available model (ordered list starts with env preference)
        default = available_models[0] if available_models else "ollama"

        # Routing rules (customize based on your needs)
        env_preferred = default  # first in the ordered list
        rules = {
            # Complex tasks -> more powerful models
            ("complex", "gemini"): True,
            ("complex", "openai"): True,
            
            # Indonesian language -> prefer models with good multilingual support
            ("id", "gemini"): True,
            
            # Simple tasks -> fast local models (only if env prefers ollama)
            ("simple", "ollama"): env_preferred == "ollama",
            
            # Order processing -> reliable models (only if env prefers ollama)
            ("order", "ollama"): env_preferred == "ollama",
        }

        # Check rules
        for (condition, model), should_use in rules.items():
            if should_use and model in available_models:
                if condition == complexity or condition == language or condition == task_type:
                    return model

        return default

    @staticmethod
    def should_use_multi_model(text: str, task_type: str) -> bool:
        """
        Determine if multi-model comparison should be used.
        
        Returns:
            True if request warrants multi-model processing
        """
        complexity = ConditionalRouter.assess_complexity(text)
        
        # Use multi-model for complex queries or critical tasks
        if complexity == "complex":
            return True
        
        # For orders, might want double-checking
        if task_type == "order" and len(text.split()) > 5:
            return True
        
        return False

    @staticmethod
    def analyze_message(text: str, task_type: str = None) -> Dict[str, Any]:
        """
        Comprehensive message analysis for routing.
        
        Args:
            text: Input message
            task_type: Optional task type hint
            
        Returns:
            Dict with language, complexity, recommended_model, use_multi
        """
        language = ConditionalRouter.detect_language(text)
        complexity = ConditionalRouter.assess_complexity(text)
        use_multi = ConditionalRouter.should_use_multi_model(text, task_type or "unknown")
        recommended_model = ConditionalRouter.select_model_for_task(
            task_type or "unknown",
            language,
            complexity,
        )

        return {
            "language": language,
            "complexity": complexity,
            "recommended_model": recommended_model,
            "use_multi_model": use_multi,
            "word_count": len(text.split()),
        }
