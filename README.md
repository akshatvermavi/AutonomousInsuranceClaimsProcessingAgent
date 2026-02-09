## Autonomous Insurance Claims Processing Agent

This project is a lightweight agent that processes FNOL (First Notice of Loss) documents and:

- Extracts key fields (policy, incident, parties, asset, and mandatory fields).
- Identifies missing mandatory fields and simple inconsistencies.
- Classifies the claim and routes it to the correct workflow.
- Provides a short explanation for the routing decision.

### Features

- Supports FNOL documents in **PDF** (text-based) and **TXT** formats.
- Extraction logic tuned for ACORD-style automobile loss notices but works with other structured text FNOLs using label-based matching.
- Outputs a JSON object per claim with:
  - `extractedFields`
  - `missingFields`
  - `recommendedRoute`
  - `reasoning`

### Project Structure

- `src/claims_agent/extraction.py` – document loading and field extraction.
- `src/claims_agent/routing.py` – missing-field detection and routing rules.
- `src/claims_agent/main.py` – CLI entrypoint that ties everything together.
- `requirements.txt` – Python dependencies.

### Installation

1. Create and activate a virtual environment (recommended):

```bash
cd AICPA
python -m venv .venv
.venv\Scripts\activate  # on Windows
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

### Usage

Run the agent on one or more FNOL documents:

```bash
python -m claims_agent.main path\to\fnol1.pdf
```

Or for multiple files:

```bash
python -m claims_agent.main path\to\fnol1.pdf path\to\fnol2.txt
```

By default the script prints a JSON result per input file to stdout. Each result has the form:

```json
{
  "sourceFile": "path/to/fnol1.pdf",
  "extractedFields": {},
  "missingFields": [],
  "recommendedRoute": "",
  "reasoning": ""
}
```

### Extracted Fields

The `extractedFields` object is grouped by category:

- `policyInformation`
  - `policyNumber`
  - `policyholderName`
  - `effectiveDates`
- `incidentInformation`
  - `date`
  - `time`
  - `location`
  - `description`
- `involvedParties`
  - `claimant`
  - `thirdParties`
  - `contactDetails`
- `assetDetails`
  - `assetType`
  - `assetId`
  - `estimatedDamage`
- `otherMandatoryFields`
  - `claimType`
  - `attachments`
  - `initialEstimate`

Any field that cannot be confidently extracted is set to `null` and listed in `missingFields`.

### Routing Rules

Routing follows the assessment brief:

- If **any mandatory field** is missing → `Manual review`.
- Else if **claim type = injury** → `Specialist Queue`.
- Else if **description** contains `fraud`, `inconsistent`, or `staged` → `Investigation`.
- Else if **estimated damage < 25000** → `Fast-track`.
- Otherwise → `Standard`.

The `reasoning` field summarizes which rules were triggered.

### Assumptions & Limitations

- PDFs must be text-based (not pure scans). For image-only PDFs you will need OCR (not included by default).
- Extraction relies on common FNOL / ACORD-style labels such as `POLICY NUMBER`, `DATE OF LOSS`, `DESCRIPTION OF ACCIDENT`, etc. If your documents use very different wording, you may need to adjust regex patterns in `extraction.py`.
- This is a simple rule-based prototype; it does not use ML models for NLP understanding.

### Running Tests (Optional)

At this stage there are no automated tests included. You can manually validate behavior by running the CLI on your sample FNOL PDFs/TXTs and inspecting the JSON output.

