import json
from pathlib import Path
from functools import lru_cache
from difflib import SequenceMatcher
from typing import Optional, Dict, Any, List

FAQ_PATH = Path(__file__).resolve().parent.parent / "data" / "faq.json"


@lru_cache()
def _load_faq() -> List[Dict[str, Any]]:
	if not FAQ_PATH.exists():
		return []
	try:
		return json.loads(FAQ_PATH.read_text(encoding="utf-8"))
	except Exception:
		return []


def _similarity(a: str, b: str) -> float:
	return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def match_faq(user_message: str, threshold: float = 0.62) -> Optional[str]:
	"""
	Try to match a user message to a canned FAQ answer.
	Returns the answer string if a match is found.
	"""
	if not user_message:
		return None
	msg = user_message.strip().lower()
	faqs = _load_faq()

	best = (0.0, None)
	for item in faqs:
		question = (item.get("question") or "").strip().lower()
		aliases = item.get("aliases") or []
		answer = item.get("answer")

		if not answer:
			continue

		# Direct substring check
		if question and question in msg or msg in question:
			return answer
		for alias in aliases:
			if not alias:
				continue
			alias_l = alias.lower()
			if alias_l in msg or msg in alias_l:
				return answer

		# Similarity check
		if question:
			score = _similarity(msg, question)
			if score > best[0]:
				best = (score, answer)
		for alias in aliases:
			if not alias:
				continue
				continue
			score = _similarity(msg, alias)
			if score > best[0]:
				best = (score, answer)

	if best[0] >= threshold:
		return best[1]
	return None
