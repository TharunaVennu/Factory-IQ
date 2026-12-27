const authForm = document.getElementById("authForm");
const nameField = document.getElementById("nameField");
const fullName = document.getElementById("fullName");
const email = document.getElementById("email");
const password = document.getElementById("password");
const welcomeLabel = document.getElementById("welcomeLabel");
const formTitle = document.getElementById("formTitle");
const formDescription = document.getElementById("formDescription");
const submitButton = document.getElementById("submitButton");
const switchText = document.getElementById("switchText");
const errorMessage = document.getElementById("errorMessage");
const togglePassword = document.getElementById("togglePassword");

const EMAIL_PATTERN = /^[^\s@]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}$/;

let isRegisterMode = false;
let isSubmitting = false;

function setMessage(message, isSuccess = false) {
    errorMessage.textContent = message;
    errorMessage.classList.toggle("success", isSuccess);
}

function resetPasswordVisibility() {
    password.type = "password";
    togglePassword.textContent = "Show";
    togglePassword.setAttribute("aria-label", "Show password");
}

function setMode(registerMode) {
    isRegisterMode = registerMode;

    if (isRegisterMode) {
        welcomeLabel.textContent = "GET STARTED";
        formTitle.textContent = "Create your account";
        formDescription.textContent = "Register using your own email and password.";
        nameField.classList.remove("hidden");
        fullName.required = true;
        password.setAttribute("autocomplete", "new-password");
        submitButton.textContent = "Create Account →";
        switchText.innerHTML =
            'Already have an account? <a href="#" id="switchMode">Sign In</a>';
    } else {
        welcomeLabel.textContent = "WELCOME BACK";
        formTitle.textContent = "Sign in to your account";
        formDescription.textContent = "Enter your registered email and password.";
        nameField.classList.add("hidden");
        fullName.required = false;
        password.setAttribute("autocomplete", "current-password");
        submitButton.textContent = "Sign In →";
        switchText.innerHTML =
            'Don\'t have an account? <a href="#" id="switchMode">Create Account</a>';
    }

    resetPasswordVisibility();
}

// Switch between Login and Registration
switchText.addEventListener("click", function(event) {
    if (event.target.id !== "switchMode") return;

    event.preventDefault();

    if (isSubmitting) return;

    authForm.reset();
    setMessage("");
    setMode(!isRegisterMode);
});

// Show or hide password
togglePassword.addEventListener("click", function() {
    if (password.type === "password") {
        password.type = "text";
        togglePassword.textContent = "Hide";
        togglePassword.setAttribute("aria-label", "Hide password");
    } else {
        resetPasswordVisibility();
    }
});

// Register or Login using Flask backend
authForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    if (isSubmitting) return;

    setMessage("");

    const enteredName = fullName.value.trim();
    const enteredEmail = email.value.trim().toLowerCase();
    const enteredPassword = password.value;

    if (isRegisterMode) {
        if (!enteredName || !enteredEmail || !enteredPassword) {
            setMessage("Please fill in all fields.");
            return;
        }

        if (!EMAIL_PATTERN.test(enteredEmail)) {
            setMessage("Please enter a valid email address.");
            return;
        }

        if (enteredPassword.length < 8) {
            setMessage("Password must contain at least 8 characters.");
            return;
        }
    } else {
        if (!enteredEmail || !enteredPassword) {
            setMessage("Please enter both email and password.");
            return;
        }

        if (!EMAIL_PATTERN.test(enteredEmail)) {
            setMessage("Please enter a valid email address.");
            return;
        }
    }

    const requestData = isRegisterMode
        ? {
            name: enteredName,
            email: enteredEmail,
            password: enteredPassword
        }
        : {
            email: enteredEmail,
            password: enteredPassword
        };

    const endpoint = isRegisterMode ? "/api/register" : "/api/login";

    isSubmitting = true;
    submitButton.disabled = true;
    submitButton.textContent = "Please wait...";

    try {
        const response = await fetch(endpoint, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "same-origin",
            body: JSON.stringify(requestData)
        });

        let result = {};
        const contentType = response.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
            result = await response.json();
        }

        if (!response.ok) {
            throw new Error(result.message || "Something went wrong. Please try again.");
        }

        if (isRegisterMode) {
            authForm.reset();
            setMode(false);
            email.value = enteredEmail;
            password.focus();
            setMessage(
                result.message || "Account created successfully. Please sign in.",
                true
            );
        } else {
            window.location.href = result.redirect || "/dashboard";
        }
    } catch (error) {
        setMessage(error.message || "Unable to connect to the server.");
    } finally {
        isSubmitting = false;
        submitButton.disabled = false;
        submitButton.textContent = isRegisterMode ? "Create Account →" : "Sign In →";
    }
});
