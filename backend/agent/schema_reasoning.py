"""
Optional LLM-based schema reasoning (Unsloth or other API).
Given drift description and last error, suggest repair action (e.g. remap base_fare -> initial_price).
"""

from typing import Optional


def suggest_repair(
    drift_description: str,
    last_error: str,
    api_key: Optional[str] = None,
) -> Optional[str]:
    """
    Use LLM to suggest a repair action. Returns action name or None.
    When Unsloth/API is not configured, returns a heuristic suggestion based on keywords.
    """
    # Heuristic fallback
    if "initial_price" in drift_description or "base_fare" in drift_description:
        if "400" in last_error or "fare" in last_error.lower() or "key" in last_error.lower():
            return "remap_base_fare_to_initial_price"
    if "dispatch" in drift_description or "match_driver" in drift_description:
        if "404" in last_error:
            return "use_dispatch_v2"
    if "rating" in drift_description or "4.7" in drift_description:
        if "400" in last_error or "rating" in last_error.lower():
            return "retry_policy_or_new_driver"
    # TODO: call Unsloth inference API when api_key provided
    # response = unsloth_client.chat(drift_description, last_error)
    # return response.suggested_action
    return None
