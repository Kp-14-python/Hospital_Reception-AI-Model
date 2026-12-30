const signinDialog = document.getElementById("signinDialog");
const openSigninButton = document.getElementById("openSignin");
const closeSigninButton = document.getElementById("closeSignin");
const signinForm = document.getElementById("signinForm");
const registrationForm = document.getElementById("registrationForm");
const signinPanel = document.getElementById("signinPanel");
const registrationPanel = document.getElementById("registrationPanel");
const signinTitle = document.getElementById("signinTitle");
const signinEyebrow = document.getElementById("signinEyebrow");
const signinDescription = document.getElementById("signinDescription");
const signinStatus = document.getElementById("signinStatus");

function showSigninForm() {
    signinPanel.hidden = false;
    registrationPanel.hidden = true;
    signinEyebrow.textContent = "WELCOME BACK";
    signinTitle.textContent = "Sign in";
    signinDescription.textContent =
        "This demo form is not connected to account sign-in yet. Do not enter real credentials.";
    signinStatus.textContent = "";
}

function showRegistrationForm() {
    signinPanel.hidden = true;
    registrationPanel.hidden = false;
    signinEyebrow.textContent = "JOIN CARECONNECT";
    signinTitle.textContent = "Create your account";
    signinDescription.textContent =
        "Account creation is not connected yet. Do not enter real personal information.";
    signinStatus.textContent = "";
}

openSigninButton.addEventListener("click", () => {
    signinForm.reset();
    registrationForm.reset();
    showSigninForm();
    signinDialog.showModal();
});

closeSigninButton.addEventListener("click", () => {
    signinDialog.close();
});

signinDialog.addEventListener("click", (event) => {
    if (event.target === signinDialog) {
        signinDialog.close();
    }
});

signinDialog.addEventListener("close", () => {
    signinForm.reset();
    registrationForm.reset();
    showSigninForm();
});

document.getElementById("openRegistration").addEventListener(
    "click",
    showRegistrationForm
);

document.getElementById("backToSignin").addEventListener(
    "click",
    showSigninForm
);

signinForm.addEventListener("submit", (event) => {
    event.preventDefault();
    signinForm.reset();
    signinStatus.textContent =
        "Sign-in is not connected yet. No credentials were submitted.";
});

registrationForm.addEventListener("submit", (event) => {
    event.preventDefault();

    const password = document.getElementById("registerPassword").value;
    const confirmation = document.getElementById("confirmPassword").value;

    if (password !== confirmation) {
        signinStatus.textContent = "The passwords do not match.";
        return;
    }

    registrationForm.reset();
    signinStatus.textContent =
        "Account creation is not connected yet. No information was submitted.";
});
