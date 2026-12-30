

from database import doctors, setup_database

# Connect to MongoDB
if not setup_database():
    raise SystemExit("MongoDB connection failed")

sample_doctors = [
    {
        "name": "Dr. Sarah Johnson",
        "department": "Cardiology",
        "available_days": ["Monday", "Wednesday", "Friday"]
    },
    {
        "name": "Dr. Michael Chen",
        "department": "Neurology",
        "available_days": ["Tuesday", "Thursday"]
    },
    {
        "name": "Dr. Emily Wilson",
        "department": "Dermatology",
        "available_days": ["Monday", "Tuesday", "Friday"]
    },
    {
        "name": "Dr. David Brown",
        "department": "Orthopedics",
        "available_days": ["Wednesday", "Thursday", "Friday"]
    },
    {
        "name": "Dr. Olivia Smith",
        "department": "General Medicine",
        "available_days": ["Monday", "Tuesday", "Wednesday"]
    }
]

for doctor in sample_doctors:
    doctors.update_one(
        {"name": doctor["name"]},
        {"$set": doctor},
        upsert=True
    )

print("Doctors added successfully!")
