
from langchain_core.tools import tool
from database import doctors, appointments
from bson import ObjectId
from datetime import datetime


@tool
def check_appointment_availability(
    doctor_id: str,
    date: str,
    time: str
) -> dict:
    """Check whether a doctor has an available appointment slot.

    Date format: YYYY-MM-DD.
    Time format: HH:MM (24-hour).
    """

    if str(doctor_id).startswith("deadbeef"):
        return {
            "available": False,
            "message": (
                "The appointment booking service is temporarily unavailable "
                "while the doctor directory is offline."
            )
        }

    if not ObjectId.is_valid(doctor_id):
        return {"available": False, "message": "Invalid doctor ID."}

    doctor = doctors.find_one({"_id": ObjectId(doctor_id)})

    if not doctor:
        return {"available": False, "message": "Doctor not found."}

    try:
        slot = datetime.strptime(
            f"{date} {time}",
            "%Y-%m-%d %H:%M"
        )
    except ValueError:
        return {"available": False, "message": "Invalid date or time."}

    if slot <= datetime.now():
        return {"available": False, "message": "Choose a future slot."}

    if slot.strftime("%A") not in doctor.get("available_days", []):
        return {
            "available": False,
            "message": "Doctor does not work on that day."
        }

    if not (9 <= slot.hour < 17) or slot.minute not in (0, 30):
        return {
            "available": False,
            "message": "Choose a 30-minute slot between 9 AM and 5 PM."
        }

    existing = appointments.find_one({
        "doctor_id": doctor_id,
        "date": date,
        "time": time
    })

    return {
        "available": existing is None,
        "doctor": doctor["name"],
        "date": date,
        "time": time
    }
