from app.models.schemas import MappingRecommendation, ValidationResults


def decide(
    mappings: list[MappingRecommendation], validation: ValidationResults
) -> tuple[str, float, str, list[str]]:
    rules: list[str] = []

    def add_rule(rule: str) -> None:
        if rule not in rules:
            rules.append(rule)

    for mapping in mappings:
        if mapping.status in {"DIRECT_MAP", "TRANSFORM"}:
            name_rule = (
                "EXACT_NAME_COMPATIBLE_TYPE"
                if any("Exact normalized field name" in item for item in mapping.evidence)
                else "KNOWN_ALIAS_COMPATIBLE_TYPE"
            )
            add_rule(name_rule)
        if mapping.status == "TRANSFORM":
            add_rule("CONVERTIBLE_TYPE_REQUIRES_TRANSFORM")
        elif mapping.status == "DEFAULT":
            add_rule("CONFIGURED_TARGET_DEFAULT")
        elif mapping.status == "UNMAPPED":
            add_rule("OPTIONAL_TARGET_LEFT_UNMAPPED")
        elif mapping.status == "REVIEW":
            add_rule("AMBIGUOUS_OR_UNSAFE_MAPPING_REQUIRES_HUMAN_REVIEW")

    if validation.required_coverage < 1:
        add_rule("REQUIRED_TARGET_REQUIRES_MAPPING_OR_DEFAULT")
    if validation.relationship_conflicts:
        add_rule("UNPRESERVED_RELATIONSHIP_REQUIRES_REVIEW")

    if validation.required_coverage < 1:
        status = "BLOCKED"
        summary = "Required target fields are unresolved; resolve them before migration."
    elif validation.relationship_conflicts or any(
        mapping.status == "REVIEW" for mapping in mappings
    ):
        status = "REVIEW_REQUIRED"
        summary = "Review flagged mappings and relationship conflicts before migration."
    else:
        status = "READY"
        summary = "Mappings passed deterministic checks; review transformation steps before use."
    score = (
        sum(mapping.confidence for mapping in mappings) / len(mappings)
        if mappings
        else 0
    )
    return status, round(score, 3), summary, rules
