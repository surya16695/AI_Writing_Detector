import json

from .heuristics import heuristic_score
from .stats import statistical_features
from .llm import llm_detect


AI_SCORE_THRESHOLD = 1.0
LLM_WEIGHT = 0.65
HEURISTIC_WEIGHT = 0.35
STRONG_AI_CONFIDENCE = 75
STRONG_HUMAN_CONFIDENCE = 85
FINAL_AI_LABEL_THRESHOLD = 60


def _extract_json_object(text):
    if not text:
        return None

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None

    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def _normalize_confidence(value):
    if not isinstance(value, (int, float)):
        return None

    value = float(value)
    if 0 <= value <= 1:
        value *= 100
    return max(0.0, min(100.0, value))


def _heuristic_ai_confidence(base_score):
    # Lower scores currently indicate more AI-like text in our heuristics.
    if base_score <= AI_SCORE_THRESHOLD:
        distance = (AI_SCORE_THRESHOLD - base_score) / AI_SCORE_THRESHOLD
        return max(0.0, min(100.0, 50 + (distance * 50)))

    distance = (base_score - AI_SCORE_THRESHOLD) / AI_SCORE_THRESHOLD
    return max(0.0, min(100.0, 50 - min(distance * 50, 50)))


def _parse_llm_analyses(llm_result):
    parsed = _extract_json_object(llm_result)
    if not parsed:
        return None, []

    analyses = parsed.get("analyses")
    if not isinstance(analyses, list):
        return parsed, []

    normalized = []
    for analysis in analyses:
        if not isinstance(analysis, dict):
            continue

        model = analysis.get("model")
        content = analysis.get("content")
        error = analysis.get("error")
        parsed_content = _extract_json_object(content) if isinstance(content, str) else None

        entry = {
            "model": model,
            "content": content,
        }
        if error:
            entry["error"] = error
        if parsed_content:
            confidence = _normalize_confidence(parsed_content.get("confidence"))
            label = parsed_content.get("label")
            if label in {"AI", "Human"} and confidence is not None:
                entry["parsed"] = {
                    "label": label,
                    "confidence": round(confidence, 2),
                    "reason": parsed_content.get("reason", ""),
                }
                entry["ai_confidence"] = confidence if label == "AI" else 100 - confidence

        normalized.append(entry)

    return parsed, normalized


def classify(text):
    heuristics = heuristic_score(text)
    stats = statistical_features(text)

    base_score = heuristics["score"] + (stats["entropy"] * 0.01)
    heuristic_ai_confidence = _heuristic_ai_confidence(base_score)
    heuristic_label = "AI" if base_score <= AI_SCORE_THRESHOLD else "Human"

    label = heuristic_label
    confidence = heuristic_ai_confidence if heuristic_label == "AI" else 100 - heuristic_ai_confidence

    result = {
        "label": label,
        "confidence": round(confidence, 2),
        "features": {
            **heuristics,
            **stats,
            "base_score": round(base_score, 4),
            "heuristic_ai_confidence": round(heuristic_ai_confidence, 2),
        },
    }

    # optional LLM refinement
    llm_result = llm_detect(text)
    if llm_result:
        result["llm_analysis"] = llm_result
        parsed_llm, llm_analyses = _parse_llm_analyses(llm_result)

        if parsed_llm:
            result["llm_analysis_parsed"] = parsed_llm
        if llm_analyses:
            result["llm_model_analyses"] = llm_analyses

            scored_analyses = [analysis for analysis in llm_analyses if "ai_confidence" in analysis]
            if scored_analyses:
                llm_ai_confidence = sum(analysis["ai_confidence"] for analysis in scored_analyses) / len(scored_analyses)
                strong_ai_vote = any(analysis["ai_confidence"] >= STRONG_AI_CONFIDENCE for analysis in scored_analyses)
                strong_human_votes = sum(1 for analysis in scored_analyses if analysis["ai_confidence"] <= (100 - STRONG_HUMAN_CONFIDENCE))
                combined_ai_confidence = (
                    heuristic_ai_confidence * HEURISTIC_WEIGHT
                    + llm_ai_confidence * LLM_WEIGHT
                )
                final_ai_confidence = combined_ai_confidence

                # Use stricter overrides so obvious machine-generated text is not
                # diluted away by the blended score.
                if heuristic_ai_confidence >= STRONG_AI_CONFIDENCE or strong_ai_vote:
                    final_ai_confidence = max(heuristic_ai_confidence, llm_ai_confidence, combined_ai_confidence)
                elif (
                    heuristic_ai_confidence <= (100 - STRONG_HUMAN_CONFIDENCE)
                    and strong_human_votes == len(scored_analyses)
                ):
                    final_ai_confidence = min(heuristic_ai_confidence, llm_ai_confidence, combined_ai_confidence)

                result["label"] = "AI" if final_ai_confidence >= FINAL_AI_LABEL_THRESHOLD else "Human"
                result["confidence"] = round(
                    final_ai_confidence if result["label"] == "AI" else 100 - final_ai_confidence,
                    2,
                )
                result["features"]["llm_ai_confidence"] = round(llm_ai_confidence, 2)
                result["features"]["combined_ai_confidence"] = round(combined_ai_confidence, 2)
                result["features"]["final_ai_confidence"] = round(final_ai_confidence, 2)

    return result
