from app.models.schemas import DemoScenario


SCENARIOS = [
    DemoScenario(
        id="simple-schema",
        name="Simple schema",
        description="Matching names and compatible types produce direct mappings.",
        request={
            "source_schema": {
                "name": "Legacy CRM",
                "tables": [
                    {
                        "name": "contacts",
                        "columns": [
                            {"name": "id", "type": "integer", "required": True, "primary_key": True},
                            {"name": "email", "type": "string", "required": True},
                            {"name": "created_at", "type": "datetime"},
                        ],
                    }
                ],
            },
            "destination_schema": {
                "name": "Unified CRM",
                "tables": [
                    {
                        "name": "contacts",
                        "columns": [
                            {"name": "id", "type": "integer", "required": True, "primary_key": True},
                            {"name": "email", "type": "string", "required": True},
                            {"name": "created_at", "type": "datetime"},
                        ],
                    }
                ],
            },
            "sample_rows": {
                "contacts": [
                    {"id": 101, "email": "mira@example.test", "created_at": "2025-01-03T11:24:00"}
                ]
            },
        },
    ),
    DemoScenario(
        id="naming-mismatch",
        name="Naming mismatch",
        description="Known aliases and type conversion are surfaced with evidence.",
        request={
            "source_schema": {
                "name": "Salesforce Export",
                "tables": [
                    {
                        "name": "customer",
                        "columns": [
                            {"name": "customer_id", "type": "string", "required": True},
                            {"name": "email_address", "type": "string"},
                            {"name": "created_on", "type": "string"},
                        ],
                    }
                ],
            },
            "destination_schema": {
                "name": "Target CRM",
                "tables": [
                    {
                        "name": "customer",
                        "columns": [
                            {"name": "id", "type": "integer", "required": True},
                            {"name": "email", "type": "string"},
                            {"name": "created_at", "type": "datetime"},
                        ],
                    }
                ],
            },
            "sample_rows": {
                "customer": [
                    {"customer_id": "204", "email_address": "alex@example.test", "created_on": "2024-06-02"}
                ]
            },
            "aliases": {
                "customer.id": ["customer.customer_id"],
                "customer.email": ["email_address"],
                "customer.created_at": ["created_on"],
            },
        },
    ),
    DemoScenario(
        id="relationship-mismatch",
        name="Relationship mismatch",
        description="An absent source relationship is flagged for human review.",
        request={
            "source_schema": {
                "name": "Flat Export",
                "tables": [
                    {
                        "name": "accounts",
                        "columns": [{"name": "id", "type": "integer", "primary_key": True}],
                    },
                    {
                        "name": "contacts",
                        "columns": [
                            {"name": "id", "type": "integer", "primary_key": True},
                            {"name": "account_code", "type": "string"},
                        ],
                    },
                ],
            },
            "destination_schema": {
                "name": "Relational CRM",
                "tables": [
                    {
                        "name": "accounts",
                        "columns": [{"name": "id", "type": "integer", "primary_key": True}],
                    },
                    {
                        "name": "contacts",
                        "columns": [
                            {"name": "id", "type": "integer", "primary_key": True},
                            {
                                "name": "account_id",
                                "type": "integer",
                                "required": True,
                                "foreign_key": "accounts.id",
                            },
                        ],
                    },
                ],
                "relationships": [
                    {
                        "name": "contact_account",
                        "source_table": "contacts",
                        "source_field": "account_id",
                        "target_table": "accounts",
                        "target_field": "id",
                    }
                ],
            },
            "aliases": {"contacts.account_id": ["contacts.account_code"]},
        },
    ),
]
