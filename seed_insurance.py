from database import db

insurance_collection = db["insurance_policies"]

# Acceptance values are examples for testing only.
policies = [
    {
        "provider": "Provincial and Territorial Health Plans",
        "accepted": True,
        "notes": (
            "Coverage depends on the province or territory and the "
            "medical service."
        )
    },
    {
        "provider": "Federal Health Programs",
        "accepted": True,
        "notes": (
            "Eligibility and coverage depend on the specific federal "
            "program."
        )
    },
    {
        "provider": "Private and Supplemental Health Insurance",
        "accepted": True,
        "notes": "Acceptance depends on the insurer, plan, and treatment."
    },
    {
        "provider": "Visitor / Travel Medical Insurance (and Self-Pay)",
        "accepted": True,
        "notes": (
            "Travel insurance requires verification. Self-pay patients "
            "may need to pay directly."
        )
    }
]

# Remove previous demo insurance records.
insurance_collection.delete_many({})

# Insert the four new categories.
for policy in policies:
    policy["provider_key"] = policy["provider"].casefold()

insurance_collection.insert_many(policies)
insurance_collection.create_index("provider_key", unique=True)

print("Insurance categories updated successfully!")
print("Total categories:", insurance_collection.count_documents({}))
