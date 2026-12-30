
from database import db

collection = db["insurance_policies"]

for policy in collection.find():
    collection.update_one(
        {"_id": policy["_id"]},
        {
            "$set": {
                "provider_key": policy["provider"].strip().casefold()
            }
        }
    )

collection.create_index("provider_key", unique=True)

print("Insurance records updated successfully.")