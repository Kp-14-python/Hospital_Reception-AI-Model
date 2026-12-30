
import logging
import os
import hashlib
from datetime import datetime
from urllib.parse import quote_plus
from uuid import uuid4

from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

logger = logging.getLogger(__name__)

# Load .env from the same folder as database.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# Read credentials
username = os.getenv("MONGO_USERNAME")
password = os.getenv("MONGO_PASSWORD")
host = os.getenv("MONGO_HOST")

# Check credentials
if not username or not password or not host:
    raise ValueError(
        "MONGO_USERNAME, MONGO_PASSWORD or MONGO_HOST "
        "is missing from .env"
    )

# Encode special characters
username = quote_plus(username)
password = quote_plus(password)

# Create MongoDB connection string
MONGODB_URI = (
    f"mongodb+srv://{username}:{password}@{host}/"
    f"?retryWrites=true&w=majority"
)

# Connect to MongoDB Atlas
client = MongoClient(
    MONGODB_URI,
    connectTimeoutMS=5000,
    socketTimeoutMS=10000,
    serverSelectionTimeoutMS=5000,
    waitQueueTimeoutMS=5000
)

# Hospital database
db = client[os.getenv("MONGODB_DATABASE", "hospital_reception_ai")]

doctors = db["doctors"]
appointments = db["appointments"]
patients = db["patients"]

FALLBACK_DOCTOR_DIRECTORY = [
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


def _fallback_doctor_id(name):
    digest = hashlib.sha1(name.encode("utf-8")).hexdigest()[:16]
    return "deadbeef" + digest


def setup_database():
    if is_database_available():
        logger.info("MongoDB Atlas connected successfully")
        return True
    return False


def is_database_available():
    try:
        client.admin.command("ping")
        return True

    except PyMongoError as error:
        logger.warning("MongoDB health check failed: %s", error)
        return False


def get_doctors():
    result = []

    try:
        for doctor in doctors.find():
            result.append({
                "id": str(doctor["_id"]),
                "name": doctor["name"],
                "department": doctor["department"],
                "available_days": doctor.get("available_days", [])
            })
    except PyMongoError:
        logger.warning("Doctor directory database lookup failed")
        result = []

    if not result:
        for doctor in FALLBACK_DOCTOR_DIRECTORY:
            result.append({
                "id": _fallback_doctor_id(doctor["name"]),
                "name": doctor["name"],
                "department": doctor["department"],
                "available_days": doctor["available_days"],
            })

    return result


def book_appointment(patient_name, doctor_id, date, time, patient_id=None):
    """Book an appointment for an existing patient or create a patient record."""

    if not patient_name.strip():
        return {"success": False, "message": "Patient name is required."}

    if not ObjectId.is_valid(doctor_id):
        return {"success": False, "message": "Invalid doctor ID."}

    doctor = doctors.find_one({"_id": ObjectId(doctor_id)})

    if not doctor:
        return {"success": False, "message": "Doctor not found."}

    try:
        appointment_dt = datetime.strptime(
            f"{date} {time}", "%Y-%m-%d %H:%M"
        )
    except ValueError:
        return {"success": False, "message": "Invalid date or time format."}

    if appointment_dt <= datetime.now():
        return {"success": False, "message": "Choose a future appointment."}

    day = appointment_dt.strftime("%A")

    if day not in doctor.get("available_days", []):
        return {
            "success": False,
            "message": f"{doctor['name']} is not available on {day}."
        }

    # Example reception hours; replace with verified scheduling rules
    if not (9 <= appointment_dt.hour < 17) or appointment_dt.minute not in (0, 30):
        return {
            "success": False,
            "message": "Choose a 30-minute slot between 9 AM and 5 PM."
        }

    appointments.create_index(
        [("doctor_id", 1), ("date", 1), ("time", 1)],
        unique=True
    )

    if patient_id is not None:
        patient = patients.find_one({
            "patient_id": patient_id
        })
        if not patient:
            return {
                "success": False,
                "message": "Patient account not found."
            }

    created_patient_id = None
    try:
        if patient_id is None:
            patient_id = create_patient(patient_name.strip())
            created_patient_id = patient_id

        result = appointments.insert_one({
            "patient_id": patient_id,
            "patient_name": patient_name.strip(),
            "doctor_id": doctor_id,
            "doctor_name": doctor["name"],
            "department": doctor["department"],
            "date": date,
            "time": time,
            "status": "confirmed",
            "created_at": datetime.now()
        })

    except DuplicateKeyError:
        if created_patient_id is not None:
            patients.delete_one({"patient_id": created_patient_id})
        return {
            "success": False,
            "message": "This appointment slot is already booked."
        }
    except PyMongoError:
        if created_patient_id is not None:
            patients.delete_one({"patient_id": created_patient_id})
        raise

    return {
        "success": True,
        "appointment_id": str(result.inserted_id),
        "patient_id": patient_id,
        "message": "Appointment booked successfully!"
    }


def get_appointments():
    """Retrieve all appointments from MongoDB."""
    results = []
    for appointment in appointments.find().sort("date", 1):
        results.append({
            "id": str(appointment["_id"]),
            "patient_name": appointment.get("patient_name"),
            "doctor_name": appointment.get("doctor_name"),
            "department": appointment.get("department"),
            "date": appointment.get("date"),
            "time": appointment.get("time"),
            "status": appointment.get("status")
        })
    return results


def cancel_appointment_by_id(appointment_id):
    """Cancel a confirmed appointment by its ID."""
    if not ObjectId.is_valid(appointment_id):
        return {
            "success": False,
            "message": "Invalid appointment ID."
        }

    result = appointments.update_one(
        {
            "_id": ObjectId(appointment_id),
            "status": "confirmed"
        },
        {
            "$set": {
                "status": "cancelled"
            }
        }
    )
    if result.modified_count == 0:
        return {
            "success": False,
            "message": "Appointment not found or already cancelled."
        }

    return {
        "success": True,
        "message": "Appointment cancelled successfully."
    }


def check_insurance_policy(provider_name: str) -> dict:
    """Check hospital insurance acceptance records."""
    collection = db["insurance_policies"]
    provider_name = provider_name.strip()
    if not provider_name:
        return {
            "found": False,
            "accepted": None,
            "message": "Please provide an insurance company name."
        }

    policy = collection.find_one({
        "provider_key": provider_name.casefold()
    })
    if policy is None:
        return {
            "found": False,
            "accepted": None,
            "message": "Insurance provider not found in hospital records."
        }

    return {
        "found": True,
        "provider": policy["provider"],
        "accepted": policy["accepted"],
        "notes": policy.get("notes", "")
    }


def check_insurance_category(category: str) -> dict:
    """Check a hospital insurance category in MongoDB."""
    collection = db["insurance_policies"]
    category = category.strip().casefold()
    policy = collection.find_one({
        "provider_key": category
    })
    if not policy:
        return {
            "found": False,
            "accepted": None,
            "message": "Insurance category not found."
        }

    return {
        "found": True,
        "category": policy["provider"],
        "accepted": policy["accepted"],
        "notes": policy.get("notes", ""),
        "message": (
            "This category is listed as accepted in the "
            "hospital's demo records."
            if policy["accepted"]
            else "This category is not listed as accepted."
        )
    }


def create_patient(name):
    """Create a patient record and return its unique patient ID."""
    name = name.strip()
    if not name:
        raise ValueError("Patient name is required.")

    patients.create_index("patient_id", unique=True)
    for _ in range(5):
        patient_id = "P" + uuid4().hex[:10].upper()
        try:
            patients.insert_one({
                "patient_id": patient_id,
                "name": name,
                "created_at": datetime.now()
            })
            return patient_id
        except DuplicateKeyError:
            continue

    raise RuntimeError("Unable to generate a unique patient ID.")


def get_patient_appointment_history(patient_id):
    """Retrieve appointments for a verified patient ID.

    Only call this function after authorization.
    """
    records = appointments.find(
        {"patient_id": patient_id},
        {
            "_id": 0,
            "patient_id": 1,
            "patient_name": 1,
            "doctor_id": 1,
            "doctor_name": 1,
            "department": 1,
            "date": 1,
            "time": 1,
            "status": 1
        }
    ).sort([
        ("date", -1),
        ("time", -1)
    ])
    return list(records)

def find_patient_by_id(patient_id):
    """Find a fictional patient and their appointments."""

    patient_id = patient_id.strip().upper()

    patient = patients.find_one(
        {"patient_id": patient_id},
        {"_id": 0, "patient_id": 1, "name": 1}
    )

    if not patient:
        return {
            "found": False,
            "message": "Patient ID not found."
        }

    history = get_patient_appointment_history(patient_id)

    return {
        "found": True,
        "patient_id": patient["patient_id"],
        "patient_name": patient["name"],
        "appointments": history,
        "total_appointments": len(history)
    }


if __name__ == "__main__":
    setup_database()
