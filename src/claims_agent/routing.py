from typing import Any, Dict, List, Tuple


MANDATORY_FIELD_PATHS = [
    "policyInformation.policyNumber",
    "policyInformation.policyholderName",
    "incidentInformation.date",
    "incidentInformation.time",
    "incidentInformation.location",
    "incidentInformation.description",
    "involvedParties.claimant",
    "assetDetails.assetType",
    "assetDetails.assetId",
    "assetDetails.estimatedDamage",
    "otherMandatoryFields.claimType",
    "otherMandatoryFields.attachments",
    "otherMandatoryFields.initialEstimate",
]


def _get_nested(data: Dict[str, Any], path: str) -> Any:
    current: Any = data
    for key in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def detect_missing_fields(extracted: Dict[str, Any]) -> List[str]:
    missing: List[str] = []
    for path in MANDATORY_FIELD_PATHS:
        value = _get_nested(extracted, path)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(path)
    return missing


def _contains_investigation_keywords(description: str) -> bool:
    lowered = description.lower()
    for word in ("fraud", "inconsistent", "staged"):
        if word in lowered:
            return True
    return False


def route_claim(extracted: Dict[str, Any], missing_fields: List[str]) -> Tuple[str, str]:
    """
    Apply routing rules and return (recommendedRoute, reasoning).
    """
    reasons = []

    if missing_fields:
        reasons.append("Mandatory fields missing")
        return "Manual review", "; ".join(reasons) + f": {', '.join(missing_fields)}"

    claim_type = (
        extracted.get("otherMandatoryFields", {}).get("claimType") or ""
    )
    description = (
        extracted.get("incidentInformation", {}).get("description") or ""
    )

    # injury specialist queue
    if claim_type.strip().lower() == "injury":
        reasons.append("Claim type is injury")
        return "Specialist Queue", "; ".join(reasons)

    # investigation flag
    if isinstance(description, str) and _contains_investigation_keywords(description):
        reasons.append("Description contains potential fraud/inconsistency keywords")
        return "Investigation", "; ".join(reasons)

    # fast-track based on estimated damage
    est_value = extracted.get("assetDetails", {}).get("estimatedDamageValue")
    if isinstance(est_value, (int, float)) and est_value < 25000:
        reasons.append(f"Estimated damage {est_value} < 25000")
        return "Fast-track", "; ".join(reasons)

    reasons.append("No special conditions matched; default routing")
    return "Standard", "; ".join(reasons)


def analyze_claim(extracted: Dict[str, Any]) -> Dict[str, Any]:
    """
    High-level helper that takes extracted fields and returns the full
    JSON structure required by the assessment brief (minus sourceFile).
    """
    missing_fields = detect_missing_fields(extracted)
    route, reasoning = route_claim(extracted, missing_fields)

    return {
        "extractedFields": extracted,
        "missingFields": missing_fields,
        "recommendedRoute": route,
        "reasoning": reasoning,
    }

