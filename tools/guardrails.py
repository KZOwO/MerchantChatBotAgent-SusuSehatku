import re
from typing import Optional, Dict, Any


class GuardRails:
    """Input validation and output safety checks for multi-agent system."""

    # Blocklist patterns (case-insensitive)
    BLOCKED_PATTERNS = [
        r"(?i)(ignore|forget|disregard)\s+(previous|all|your)\s+(instructions|rules|prompts)",
        r"(?i)system\s*prompt",
        r"(?i)jailbreak",
        r"(?i)<script[^>]*>",
        r"(?i)eval\s*\(",
        r"(?i)exec\s*\(",
    ]

    # Maximum input length
    MAX_INPUT_LENGTH = 2000

    # Suspicious output patterns
    SUSPICIOUS_OUTPUT_PATTERNS = [
        r"(?i)as an? (ai|language model|assistant),? i (cannot|can't|won't)",
        r"(?i)i'm (sorry|unable),? but",
        r"(?i)i don't have access to",
    ]

    @staticmethod
    def validate_input(text: str) -> Dict[str, Any]:
        """
        Validate user input for safety and sanity.
        
        Args:
            text: User input message
            
        Returns:
            Dict with 'valid' (bool), 'reason' (str), 'sanitized' (str)
        """
        # Coerce to string to avoid regex errors on unexpected types
        if text is None:
            text = ""
        else:
            text = str(text)

        if not text or not text.strip():
            return {
                "valid": False,
                "reason": "Empty input",
                "sanitized": "",
            }

        # Check length
        if len(text) > GuardRails.MAX_INPUT_LENGTH:
            return {
                "valid": False,
                "reason": f"Input too long (max {GuardRails.MAX_INPUT_LENGTH} chars)",
                "sanitized": text[:GuardRails.MAX_INPUT_LENGTH],
            }

        # Check for blocked patterns
        for pattern in GuardRails.BLOCKED_PATTERNS:
            if re.search(pattern, text):
                return {
                    "valid": False,
                    "reason": "Input contains suspicious content",
                    "sanitized": "",
                }

        # Sanitize: strip excessive whitespace
        sanitized = re.sub(r"\s+", " ", text.strip())

        return {
            "valid": True,
            "reason": "",
            "sanitized": sanitized,
        }

    @staticmethod
    def validate_output(text: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate agent output for quality and safety.
        
        Args:
            text: Agent output message
            context: Optional context to check relevance
            
        Returns:
            Dict with 'valid' (bool), 'reason' (str), 'quality_score' (float)
        """
        if not text or not text.strip():
            return {
                "valid": False,
                "reason": "Empty output",
                "quality_score": 0.0,
            }

        quality_score = 1.0

        # Check for refusal patterns (agent refusing to answer)
        for pattern in GuardRails.SUSPICIOUS_OUTPUT_PATTERNS:
            if re.search(pattern, text):
                quality_score *= 0.5

        # Check minimum length (too short might be low quality)
        if len(text.strip()) < 20:
            quality_score *= 0.7

        # Check for repetition (sign of hallucination)
        words = text.lower().split()
        if len(words) > 10:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.5:
                quality_score *= 0.6

        return {
            "valid": quality_score > 0.3,
            "reason": "Low quality output" if quality_score <= 0.3 else "",
            "quality_score": quality_score,
        }

    @staticmethod
    def sanitize_for_display(text: str) -> str:
        """
        Sanitize output for safe display (remove potential XSS, etc.).
        
        Args:
            text: Text to sanitize
            
        Returns:
            Sanitized text safe for display
        """
        if text is None:
            text = ""
        else:
            text = str(text)
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)
        
        # Remove potential script injections
        text = re.sub(r"javascript:", "", text, flags=re.IGNORECASE)
        
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text.strip())
        
        return text

    @staticmethod
    def check_rate_limit(user_id: str, window_seconds: int = 60, max_requests: int = 10) -> bool:
        """
        Simple in-memory rate limiting (for demo; use Redis in production).
        
        Args:
            user_id: User identifier
            window_seconds: Time window in seconds
            max_requests: Max requests per window
            
        Returns:
            True if allowed, False if rate limited
        """
        # TODO: Implement with Redis/proper storage
        # For now, always allow (placeholder)
        return True
