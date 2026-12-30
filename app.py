
import logging
import os
import secrets
import time

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
logging.basicConfig(level=logging.INFO)

from agent import hospital_ai
from database import (
    book_appointment,
    get_doctors,
    get_appointments,
    is_database_available,
)
from pymongo.errors import PyMongoError
from tools import check_appointment_availability, prepare_appointment
from rag import DB_PATH as HOSPITAL_RAG_PATH
from insurance_rag import DB_FOLDER as INSURANCE_RAG_PATH

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)
pending_bookings = {}
logger = logging.getLogger(__name__)


def _get_chat_id():
    if "chat_id" not in session:
        session["chat_id"] = secrets.token_hex(16)
    return session["chat_id"]


def _normalize_booking(data):
    fields = ("patient_name", "doctor_id", "date", "time")
    if not isinstance(data, dict) or any(
        not isinstance(data.get(field), str) or not data[field].strip()
        for field in fields
    ):
        raise ValueError("Prepared appointment details are incomplete.")

    booking = {field: data[field].strip() for field in fields}
    patient_id = data.get("patient_id")
    if isinstance(patient_id, str) and patient_id.strip():
        booking["patient_id"] = patient_id.strip().upper()
    doctor_name = data.get("doctor_name")
    if isinstance(doctor_name, str) and doctor_name.strip():
        booking["doctor_name"] = doctor_name.strip()
    return booking


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health():
    services = {
        "groq": (
            "configured"
            if os.getenv("GROQ_API_KEY")
            else "unavailable"
        ),
        "mongodb": (
            "available" if is_database_available() else "unavailable"
        ),
        "hospital_rag": (
            "available"
            if os.path.isdir(HOSPITAL_RAG_PATH)
            else "unavailable"
        ),
        "insurance_rag": (
            "available"
            if os.path.isdir(INSURANCE_RAG_PATH)
            else "unavailable"
        ),
    }
    status = (
        "degraded"
        if "unavailable" in services.values()
        else "ok"
    )
    return jsonify({"status": status, "services": services})


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({
            "response": "Please enter a message."
        }), 400

    chat_id = _get_chat_id()

    try:
        start_time = time.perf_counter()
        result = hospital_ai(
            message,
            session_id=chat_id
        )
        elapsed = time.perf_counter() - start_time
        app.logger.info(
            "AI response time: %.2f seconds",
            elapsed
        )

        if not isinstance(result, dict) or not isinstance(
            result.get("response"), str
        ):
            raise TypeError("The chatbot returned an invalid response.")

        booking = result.get("booking")
        if booking is not None:
            booking = _normalize_booking(booking)
            pending_bookings[chat_id] = booking

        return jsonify({
            "response": result["response"],
            "booking": booking,
        })

    except Exception:
        app.logger.exception("Hospital AI chat failed")
        return jsonify({
            "response": (
                "The AI service is temporarily unavailable. "
                "Please try again shortly."
            )
        }), 503
    
@app.route("/api/doctors", methods=["GET"])
def api_doctors():
    try:
        return jsonify({"doctors": get_doctors()})
    except Exception:
        logger.exception("Doctor list request failed")
        return jsonify({"error": "Unable to load doctors."}), 500


@app.route("/confirm-appointment", methods=["POST"])
def confirm_appointment():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("confirm") is not True:
        return jsonify({
            "success": False,
            "message": "Explicit confirmation is required."
        }), 400

    chat_id = session.get("chat_id")
    booking = pending_bookings.get(chat_id)
    if not booking:
        return jsonify({
            "success": False,
            "message": "There is no prepared appointment to confirm."
        }), 409

    try:
        availability = check_appointment_availability.invoke({
            "doctor_id": booking["doctor_id"],
            "date": booking["date"],
            "time": booking["time"],
        })
        if not availability.get("available"):
            return jsonify({
                "success": False,
                "message": availability.get(
                    "message",
                    "The appointment slot is no longer available."
                )
            }), 409

        result = book_appointment(
            patient_name=booking["patient_name"],
            doctor_id=booking["doctor_id"],
            date=booking["date"],
            time=booking["time"],
            patient_id=booking.get("patient_id")
        )
    except PyMongoError as error:
        app.logger.exception("BOOKING ERROR: %s", error)
        return jsonify({
            "success": False,
            "message": "The booking service is unavailable. Please try again."
        }), 503

    if result.get("success"):
        pending_bookings.pop(chat_id, None)

    return jsonify(result), 200 if result.get("success") else 400


@app.route("/prepare-appointment", methods=["POST"])
def prepare_appointment_route():
    data = request.get_json(silent=True)
    try:
        proposed_booking = _normalize_booking(data)
    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    try:
        result = prepare_appointment.invoke({
            field: proposed_booking[field]
            for field in ("patient_name", "doctor_id", "date", "time")
        })
    except PyMongoError as error:
        app.logger.exception("PREPARE APPOINTMENT ERROR: %s", error)
        return jsonify({
            "success": False,
            "message": "The booking service is unavailable. Please try again."
        }), 503

    if result.get("status") != "pending_confirmation":
        return jsonify({
            "success": False,
            "message": result.get(
                "message",
                "The appointment could not be prepared."
            )
        }), 409

    chat_id = _get_chat_id()
    booking = _normalize_booking(result)
    pending_bookings[chat_id] = booking
    return jsonify({"success": True, "booking": booking})


@app.route("/cancel-appointment", methods=["POST"])
def cancel_appointment():
    chat_id = session.get("chat_id")
    if chat_id:
        pending_bookings.pop(chat_id, None)
    return jsonify({"success": True})


@app.route("/admin")
def admin_dashboard():
    return render_template("admin.html")


@app.route("/api/admin/dashboard")
def admin_dashboard_data():
    try:
        doctors = get_doctors()
        appointment_list = get_appointments()
        confirmed = sum(
            1 for appointment in appointment_list
            if appointment.get("status") == "confirmed"
        )
        return jsonify({
            "total_doctors": len(doctors),
            "total_appointments": len(appointment_list),
            "confirmed_appointments": confirmed,
            "appointments": appointment_list
        })
    except Exception:
        app.logger.exception("ADMIN DASHBOARD ERROR")
        return jsonify({
            "error": "Unable to load dashboard."
        }), 500




if __name__ == "__main__":
    from waitress import serve

    serve(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
    )
