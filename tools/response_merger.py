from typing import List, Dict, Any
import statistics


class ResponseMerger:
    """Merge and compare responses from multiple models."""

    @staticmethod
    def select_best(responses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Select the best response from multiple model outputs.
        
        Args:
            responses: List of dicts with 'provider', 'text', 'quality_score' keys
            
        Returns:
            The best response dict
        """
        if not responses:
            raise ValueError("No responses to select from")

        if len(responses) == 1:
            return responses[0]

        # Sort by quality score (if available)
        scored = [r for r in responses if "quality_score" in r]
        if scored:
            return max(scored, key=lambda r: r["quality_score"])

        # Fallback: prefer longer, more detailed responses
        return max(responses, key=lambda r: len(r.get("text", "")))

    @staticmethod
    def merge_responses(responses: List[Dict[str, Any]], strategy: str = "best") -> str:
        """
        Merge multiple responses using specified strategy.
        
        Args:
            responses: List of response dicts from different models
            strategy: One of 'best', 'concat', 'vote', 'average_length'
            
        Returns:
            Merged response text
        """
        if not responses:
            return "No responses available."

        if len(responses) == 1:
            return responses[0].get("text", "")

        if strategy == "best":
            best = ResponseMerger.select_best(responses)
            return best.get("text", "")

        elif strategy == "concat":
            # Concatenate all responses with provider labels
            parts = []
            for r in responses:
                provider = r.get("provider", "unknown").title()
                text = r.get("text", "").strip()
                if text:
                    parts.append(f"[{provider}]: {text}")
            return "\n\n".join(parts)

        elif strategy == "vote":
            # Simple voting: most common response wins
            texts = [r.get("text", "").strip().lower() for r in responses]
            if not texts:
                return ""
            # Count occurrences
            from collections import Counter
            counter = Counter(texts)
            most_common = counter.most_common(1)[0][0]
            # Find original (non-lowercased) version
            for r in responses:
                if r.get("text", "").strip().lower() == most_common:
                    return r.get("text", "")
            return responses[0].get("text", "")

        elif strategy == "average_length":
            # Return response closest to average length
            lengths = [len(r.get("text", "")) for r in responses]
            avg_length = statistics.mean(lengths)
            closest = min(responses, key=lambda r: abs(len(r.get("text", "")) - avg_length))
            return closest.get("text", "")

        # Default fallback
        return responses[0].get("text", "")

    @staticmethod
    def compare_responses(responses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compare multiple responses and provide analysis.
        
        Args:
            responses: List of response dicts
            
        Returns:
            Comparison analysis dict
        """
        if not responses:
            return {"count": 0, "agreement": 0.0, "best_provider": None}

        if len(responses) == 1:
            return {
                "count": 1,
                "agreement": 1.0,
                "best_provider": responses[0].get("provider", "unknown"),
                "diversity": 0.0,
            }

        # Calculate agreement (how similar are responses)
        texts = [r.get("text", "").strip().lower() for r in responses]
        unique_texts = len(set(texts))
        agreement = 1.0 - (unique_texts - 1) / len(texts)

        # Find best provider
        best = ResponseMerger.select_best(responses)
        best_provider = best.get("provider", "unknown")

        # Calculate diversity (how different are response lengths)
        lengths = [len(r.get("text", "")) for r in responses]
        diversity = statistics.stdev(lengths) if len(lengths) > 1 else 0.0

        return {
            "count": len(responses),
            "agreement": agreement,
            "best_provider": best_provider,
            "diversity": diversity,
            "lengths": lengths,
        }
