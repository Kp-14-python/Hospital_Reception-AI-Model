
from database import (
    book_appointment,
    check_insurance_category,
    check_insurance_policy,
    get_doctors,
    get_patient_appointment_history,
    find_patient_by_id,
)
from create_appointment import check_appointment_availability
from langchain_core.tools import tool


__all__ = [
    "list_doctors",
    "create_appointment",
    "check_appointment_availability",
    "prepare_appointment",
    "verify_insurance",
    "classify_and_check_insurance",
    "get_patient_appointments",
]


@tool
def list_doctors() -> list:
    """Get the doctors and their departments from the hospital database."""
    return get_doctors()


@tool
def create_appointment(
    patient_name: str,
    doctor_id: str,
    date: str,
    time: str
) -> dict:
    """
    Book a confirmed appointment after the patient
    explicitly approves the doctor, date and time.

    date must be YYYY-MM-DD.
    time must be HH:MM in 24-hour format.
    doctor_id must come from list_doctors.
    """
    return book_appointment(
        patient_name=patient_name,
        doctor_id=doctor_id,
        date=date,
        time=time
    )
@tool
def prepare_appointment(
    patient_name: str,
    doctor_id: str,
    date: str,
    time: str,
    patient_id: str = ""
) -> dict:
    """Prepare appointment details after collecting the patient's name,
    doctor, date and time. This checks availability but does not book.
    """
    patient_name = patient_name.strip()
    patient_id = patient_id.strip().upper() if patient_id else ""
    if patient_id:
        patient = find_patient_by_id(patient_id)
        if not patient.get("found"):
            return {
                "status": "error",
                "message": "Patient ID not found."
            }

    if not patient_name:
        return {
            "status": "error",
            "message": "Patient name is required."
        }

    doctors = get_doctors()
    doctor = next(
        (doctor for doctor in doctors if doctor["id"] == doctor_id),
        None
    )
    if doctor is None:
        return {
            "status": "error",
            "message": "Doctor not found."
        }

    availability = check_appointment_availability.invoke({
        "doctor_id": doctor_id,
        "date": date,
        "time": time
    })
    if not availability.get("available"):
        return {
            "status": "error",
            "message": availability.get(
                "message",
                "This appointment slot is unavailable."
            )
        }

    return {
        "status": "pending_confirmation",
        "patient_name": patient_name,
        "patient_id": patient_id or None,
        "doctor_id": doctor_id,
        "doctor_name": doctor["name"],
        "date": date,
        "time": time
    }


@tool
def verify_insurance(provider_name: str) -> dict:
    """Check whether CareConnect Hospital accepts an insurance provider.

    Call this tool whenever a patient asks if their insurance company is
    accepted. The result only verifies provider acceptance, not individual
    policy coverage.
    """
    return check_insurance_policy(provider_name)


@tool
def classify_and_check_insurance(insurance_name: str) -> dict:
    """Classify a patient's insurance and check the matching hospital category.

    Examples include OHIP, federal health programs, private insurance, travel
    insurance and self-pay.
    """
    name = insurance_name.casefold().strip()
    categories = {
        "Provincial and Territorial Health Plans": [
            "ohip", "msp", "ahcip", "ramq",
            "provincial", "territorial"
        ],
        "Federal Health Programs": [
            "federal", "ifhp", "nihb",
            "veterans affairs"
        ],
        "Private and Supplemental Health Insurance": [
            "sun life", "manulife", "greenshield",
            "canada life", "private", "supplemental"
        ],
        "Visitor / Travel Medical Insurance (and Self-Pay)": [
            "travel", "visitor", "self-pay",
            "self pay", "uninsured"
        ]
    }

    matched_category = None
    for category, keywords in categories.items():
        if any(keyword in name for keyword in keywords):
            matched_category = category
            break

    if matched_category is None:
        return {
            "found": False,
            "accepted": None,
            "message": (
                "I couldn't identify the insurance type. "
                "Please provide the insurance name."
            )
        }

    result = check_insurance_category(matched_category)
    result["insurance_name"] = insurance_name
    return result


@tool
def get_patient_appointments(patient_id: str) -> dict:
    """Retrieve appointment history for a patient.

    This tool is only for authorized, verified patients.
    """
    appointments = get_patient_appointment_history(patient_id)
    return {
        "patient_id": patient_id,
        "appointments": appointments
    }

from langchain_core.tools import tool
from database import find_patient_by_id


@tool
def search_patient_record(patient_id: str) -> dict:
    """Look up a fictional patient record using Patient ID.

    Use only in the local demonstration or authorized
    staff interface, never in a public patient chatbot.
    """

    return find_patient_by_id(patient_id)

