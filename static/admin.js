
async function loadDashboard() {
    try {
        const response = await fetch("/api/admin/dashboard");

        if (!response.ok) {
            throw new Error("Unable to load dashboard data.");
        }

        const data = await response.json();

        document.getElementById("totalDoctors").textContent =
            data.total_doctors;

        document.getElementById("totalAppointments").textContent =
            data.total_appointments;

        document.getElementById("confirmedAppointments").textContent =
            data.confirmed_appointments;

        const table = document.getElementById("appointmentsTable");
        table.replaceChildren();

        for (const appointment of data.appointments) {
            const row = document.createElement("tr");

            const values = [
                appointment.patient_name,
                appointment.doctor_name,
                appointment.date,
                appointment.time,
                appointment.status
            ];

            for (const value of values) {
                const cell = document.createElement("td");
                cell.textContent = value ?? "N/A";
                row.appendChild(cell);
            }

            table.appendChild(row);
        }

    } catch (error) {
        console.error("DASHBOARD ERROR:", error);
        alert("Unable to load dashboard.");
    }
}

loadDashboard();
