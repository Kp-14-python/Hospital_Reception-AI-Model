
from database import db

print("DATABASE:", db.name)

print("\nCOLLECTIONS:")
print(db.list_collection_names())

print("\nDOCTORS:")
print(db["doctors"].count_documents({}))

print("\nAPPOINTMENTS:")
print(db["appointments"].count_documents({}))

print("\nAPPOINTMENT RECORDS:")
for appointment in db["appointments"].find().limit(5):
    print(appointment)
