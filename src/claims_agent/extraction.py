import re
from pathlib import Path
from typing import Any, Dict, Optional

import pdfplumber


def load_document(path: str) -> str:
    """
    Load a FNOL document and return its text content.

    Supports:
    - PDF (text-based)
    - TXT
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix == ".txt":
        return p.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        return _read_pdf(p)

    raise ValueError(f"Unsupported file type: {suffix}")


def _read_pdf(path: Path) -> str:
    text_chunks = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_chunks.append(page_text)
    return "\n".join(text_chunks)


def _search(patterns: list[str], text: str, flags: int = re.IGNORECASE) -> Optional[str]:
    """
    Try multiple regex patterns and return the first captured group found.
    """
    for pat in patterns:
        match = re.search(pat, text, flags)
        if match:
            value = match.group(1).strip()
            return value or None
    return None


def _parse_estimated_damage(raw: Optional[str]) -> Optional[float]:
    """
    Parse a monetary amount from a string like "$12,345.67".
    """
    if not raw:
        return None
    match = re.search(r"([\d.,]+)", raw)
    if not match:
        return None
    num = match.group(1).replace(",", "")
    try:
        return float(num)
    except ValueError:
        return None


def extract_fields(text: str) -> Dict[str, Any]:
    """
    Extract structured fields from the FNOL text.

    Returns a nested dictionary grouped into the categories required
    by the assessment brief.
    """
    # Normalize whitespace to make regex a bit easier
    normalized = re.sub(r"[ \t]+", " ", text)

    policy_information = {
        "policyNumber": _search(
            [
                r"POLICY NUMBER[:\s]*([A-Z0-9\-]+)",
                r"Policy No\.?[:\s]*([A-Z0-9\-]+)",
            ],
            normalized,
        ),
        "policyholderName": _search(
            [
                r"NAME OF INSURED[^\n]*?\s([A-Z][^\n]+)",
                r"Policyholder[:\s]*([A-Za-z ,.'-]+)",
            ],
            normalized,
        ),
        "effectiveDates": _search(
            [
                r"Effective Dates?[:\s]*([0-9/ \-toTO]+)",
                r"Policy Period[:\s]*([0-9/ \-toTO]+)",
            ],
            normalized,
        ),
    }

    incident_information = {
        "date": _search(
            [
                r"DATE OF LOSS[^0-9]*([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})",
                r"Date of Incident[:\s]*([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})",
            ],
            normalized,
        ),
        "time": _search(
            [
                r"TIME[^0-9]*([0-9]{1,2}:[0-9]{2}\s*(?:AM|PM)?)",
                r"Time of Incident[:\s]*([0-9]{1,2}:[0-9]{2}\s*(?:AM|PM)?)",
            ],
            normalized,
        ),
        "location": _search(
            [
                r"LOCATION OF LOSS[^\n]*?\s(.*)",
                r"Loss Location[:\s]*([^\n]+)",
            ],
            normalized,
        ),
        "description": _search(
            [
                r"DESCRIPTION OF ACCIDENT[^\n]*?\s(.*?)(?:\n\n|\Z)",
                r"Incident Description[:\s]*([\s\S]{20,500})",
            ],
            text,
            flags=re.IGNORECASE,
        ),
    }

    involved_parties = {
        "claimant": _search(
            [
                r"CLAIMANT[:\s]*([A-Za-z ,.'-]+)",
                r"Name of Claimant[:\s]*([A-Za-z ,.'-]+)",
            ],
            normalized,
        ),
        "thirdParties": _search(
            [
                r"OTHER VEHICLE / PROPERTY DAMAGED[^\n]*\n(.*)",
                r"Third Parties?[:\s]*([^\n]+)",
            ],
            normalized,
        ),
        "contactDetails": _search(
            [
                r"PHONE[^\n]*?:\s*([0-9()\-+ ]+)",
                r"Contact Details?[:\s]*([^\n]+)",
            ],
            normalized,
        ),
    }

    asset_details_raw_estimate = _search(
        [
            r"ESTIMATE AMOUNT[:\s]*([$0-9,.\s]+)",
            r"Estimated Damage[:\s]*([$0-9,.\s]+)",
        ],
        normalized,
    )
    asset_details = {
        "assetType": _search(
            [
                r"LINE OF BUSINESS[:\s]*([A-Za-z ]+)",
                r"Asset Type[:\s]*([A-Za-z ]+)",
            ],
            normalized,
        ),
        "assetId": _search(
            [
                r"V\.I\.N\.[:\s]*([A-HJ-NPR-Z0-9]+)",
                r"Asset ID[:\s]*([A-Za-z0-9\-]+)",
            ],
            normalized,
        ),
        "estimatedDamage": asset_details_raw_estimate,
        "estimatedDamageValue": _parse_estimated_damage(asset_details_raw_estimate),
    }

    other_mandatory_fields = {
        "claimType": _search(
            [
                r"Claim Type[:\s]*([A-Za-z ]+)",
                r"LINE OF BUSINESS[:\s]*([A-Za-z ]+)",
            ],
            normalized,
        ),
        "attachments": _search(
            [
                r"Attachments?[:\s]*([A-Za-z0-9 ,]+)",
            ],
            normalized,
        ),
        "initialEstimate": _search(
            [
                r"Initial Estimate[:\s]*([$0-9,.\s]+)",
            ],
            normalized,
        ),
    }

    return {
        "policyInformation": policy_information,
        "incidentInformation": incident_information,
        "involvedParties": involved_parties,
        "assetDetails": asset_details,
        "otherMandatoryFields": other_mandatory_fields,
    }

