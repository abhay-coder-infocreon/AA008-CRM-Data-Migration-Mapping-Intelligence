# UI test JSON samples

Use the frontend's **Upload JSON** control to load any of these request files, then select **Run analysis**.

- `01_direct_mapping.json` — matching field names/types and a preserved relationship. Expected: **READY**, direct mappings.
- `02_aliases_and_transforms.json` — known aliases, string-to-integer/date conversions, a destination default, and whitespace in a sample. Expected: transformation steps and evidence.
- `03_review_required_relationship.json` — required target fields are unresolved, and a relationship cannot be verified. Expected: **BLOCKED**.
- `04_review_required_relationship.json` — all required target fields have mappings, but source relationship metadata is missing. Expected: **REVIEW_REQUIRED** (not blocked).
- `05_optional_conversion_failure_review.json` — an optional integer target is matched to non-numeric text. Expected: **REVIEW_REQUIRED** with a `SAMPLE_CONVERSION_FAILED` warning.
- `06_required_conversion_failure_blocked.json` — the same invalid sample targets a required integer field. Expected: **BLOCKED** with a `SAMPLE_CONVERSION_FAILED` error.

These are request payloads for `POST /api/migrations/analyze`, not complete migration instructions. The app only analyzes schemas; it does not write or migrate production data.

- `04_review_required_relationship.json` — same relationship mismatch, with a default for the otherwise unresolved required region. Expected: **REVIEW_REQUIRED** because required coverage is complete but the destination relationship is not preserved.
