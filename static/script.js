const input = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const chatBox = document.getElementById("chatBox");

function addMessage(text, className) {
    const message = document.createElement("div");
    message.className = `message ${className}`;

    if (className === "bot") {
        const lines = text.split("\n");

        for (const line of lines) {
            const trimmed = line.trim();

            if (!trimmed) {
                continue;
            }

            const paragraph = document.createElement("p");
            const cleanText = trimmed
                .replace(/\*\*/g, "")
                .replace(/^[-*]\s+/, "");

            paragraph.textContent = cleanText;
            message.appendChild(paragraph);
        }
    } else {
        message.textContent = text;
    }

    chatBox.appendChild(message);
    scrollChat();
}

function addUserMessage(text) {
    addMessage(text, "user");
}

function addBotMessage(text) {
    addMessage(text, "bot");
}

function scrollChat() {
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const message = input.value.trim();

    if (message === "") {
        return;
    }

    addUserMessage(message);

    input.value = "";

    const thinking = document.createElement("div");
    thinking.className = "message bot";
    thinking.textContent = "Thinking...";
    chatBox.appendChild(thinking);
    scrollChat();

    sendBtn.disabled = true;
    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        thinking.remove();

        if (!response.ok) {
            throw new Error(
                data.response || data.error || `Request failed (${response.status})`
            );
        }
        addBotMessage(data.response);
        if (data.booking) {
            await doctorsReady;
            showBookingForReview(data.booking);
        }
    } catch (error) {
        console.error("ERROR:", error);
        thinking.remove();
        addBotMessage(
            error.message || "Sorry, I couldn't connect to the hospital AI system."
        );
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

const bookingForm = document.getElementById("appointmentForm");
const doctorSelect = document.getElementById("doctorSelect");
const bookingReview = document.getElementById("bookingReview");
const bookingSummary = document.getElementById("bookingSummary");
const bookingStatus = document.getElementById("bookingStatus");

let pendingBooking = null;
let pendingBookingCancellation = Promise.resolve();

async function loadDoctors() {
    try {
        const response = await fetch("/api/doctors");
        if (!response.ok) throw new Error("Could not load doctors");

        const data = await response.json();

        doctorSelect.innerHTML =
            '<option value="">Choose a doctor</option>';

        for (const doctor of data.doctors) {
            const option = document.createElement("option");
            option.value = doctor.id;
            option.textContent =
                `${doctor.name} — ${doctor.department}`;
            doctorSelect.appendChild(option);
        }
    } catch (error) {
        doctorSelect.innerHTML =
            '<option value="">Unable to load doctors</option>';
        bookingStatus.textContent = "Could not load the doctor list.";
    }
}

function showBookingForReview(booking) {
    const patientName = document.getElementById("patientName");
    const appointmentDate = document.getElementById("appointmentDate");
    const appointmentTime = document.getElementById("appointmentTime");

    patientName.value = booking.patient_name;
    appointmentDate.value = booking.date;
    appointmentTime.value = booking.time;

    let doctorOption = null;
    for (const option of doctorSelect.options) {
        if (option.value === booking.doctor_id) {
            doctorOption = option;
            break;
        }
    }

    if (!doctorOption) {
        doctorOption = document.createElement("option");
        doctorOption.value = booking.doctor_id;
        doctorOption.textContent = booking.doctor_name || booking.doctor_id;
        doctorSelect.appendChild(doctorOption);
    }

    doctorSelect.value = booking.doctor_id;
    pendingBooking = {
        patient_name: booking.patient_name,
        doctor_id: booking.doctor_id,
        date: booking.date,
        time: booking.time
    };

    bookingSummary.textContent =
        `Patient: ${booking.patient_name} | ` +
        `Doctor: ${doctorOption.textContent} | ` +
        `Date: ${booking.date} | ` +
        `Time: ${booking.time}`;
    bookingReview.hidden = false;
    bookingStatus.textContent = "";
    const appointmentSection = document.getElementById("appointment-section");
    appointmentSection.hidden = false;
    appointmentSection.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}

bookingForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const selected = doctorSelect.selectedOptions[0];

    if (!selected || !selected.value) return;

    const proposedBooking = {
        patient_name: document.getElementById("patientName").value.trim(),
        doctor_id: doctorSelect.value,
        date: document.getElementById("appointmentDate").value,
        time: document.getElementById("appointmentTime").value
    };

    const reviewButton = bookingForm.querySelector('button[type="submit"]');
    reviewButton.disabled = true;
    bookingStatus.textContent = "Checking appointment availability...";

    try {
        await pendingBookingCancellation;
        const response = await fetch("/prepare-appointment", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(proposedBooking)
        });
        const result = await response.json();

        if (!response.ok || !result.success) {
            bookingStatus.textContent =
                result.message || "The appointment could not be prepared.";
            return;
        }

        showBookingForReview(result.booking);
    } catch (error) {
        console.error("PREPARE BOOKING ERROR:", error);
        bookingStatus.textContent =
            "Could not connect to the booking service.";
    } finally {
        reviewButton.disabled = false;
    }
});

document.getElementById("cancelReview").addEventListener(
    "click",
    async () => {
        pendingBooking = null;
        bookingReview.hidden = true;
        await cancelServerPendingBooking();
    }
);

document.getElementById("confirmBooking").addEventListener(
    "click",
    async () => {
        if (!pendingBooking) return;

        const button = document.getElementById("confirmBooking");
        button.disabled = true;
        bookingStatus.textContent = "Processing appointment...";

        try {
            const response = await fetch("/confirm-appointment", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ confirm: true })
            });

            const result = await response.json();

            if (response.ok && result.success) {
                bookingStatus.textContent =
                    `Appointment confirmed! Appointment ID: ${result.appointment_id}. ` +
                    `Patient ID: ${result.patient_id}. Save this ID for your records.`;
                pendingBooking = null;
                bookingReview.hidden = true;
                bookingForm.reset();
            } else {
                bookingStatus.textContent =
                    result.message || "Booking was unsuccessful.";
            }
        } catch (error) {
            bookingStatus.textContent =
                "Could not connect to the booking service.";
        } finally {
            button.disabled = false;
        }
    }
);

const doctorsReady = loadDoctors();

input.addEventListener("keydown", function(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();

        if (!sendBtn.disabled) {
            sendMessage();
        }
    }
});

function cancelServerPendingBooking() {
    pendingBookingCancellation = fetch("/cancel-appointment", {
        method: "POST"
    }).then((response) => {
        if (!response.ok) {
            throw new Error("Could not cancel the server-side booking.");
        }
    }).catch((error) => {
        console.error("CANCEL BOOKING ERROR:", error);
        bookingStatus.textContent =
            "Could not cancel the prepared appointment.";
    });

    return pendingBookingCancellation;
}

function invalidateBookingReview() {
    if (!pendingBooking) return;

    pendingBooking = null;
    bookingReview.hidden = true;
    bookingStatus.textContent =
        "Appointment details changed. Click Review Appointment again.";
    cancelServerPendingBooking();
}

["patientName", "doctorSelect", "appointmentDate", "appointmentTime"]
    .forEach((id) => {
        const field = document.getElementById(id);
        field.addEventListener("input", invalidateBookingReview);
        if (id === "doctorSelect") {
            field.addEventListener("change", invalidateBookingReview);
        }
    });

function createInsuranceCard(insurance) {
    const card = document.createElement("div");
    card.className = "insurance-card";

    const title = document.createElement("h3");
    title.textContent = insurance.title || "Insurance";
    card.appendChild(title);

    const description = document.createElement("p");
    description.textContent = insurance.description || "";
    card.appendChild(description);

    const benefits = document.createElement("div");
    benefits.className = "insurance-benefits";

    for (const benefit of (insurance.benefits || [])) {
        const tag = document.createElement("span");
        tag.className = "insurance-benefit";
        tag.textContent = benefit;
        benefits.appendChild(tag);
    }

    card.appendChild(benefits);

    if (insurance.limitations) {
        const note = document.createElement("p");
        note.className = "insurance-note";
        note.textContent = "Note: " + insurance.limitations;
        card.appendChild(note);
    }

    return card;
}

