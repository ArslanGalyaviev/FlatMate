const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");


function showError(message) {
    const error = document.getElementById("form-error");

    error.textContent = message;
    error.classList.add("visible");
}


function hideError() {
    document.getElementById("form-error").classList.remove("visible");
}


function togglePassword() {
    const password = document.getElementById("password");
    const button = document.querySelector(".password-toggle");

    if (password.type === "password") {
        password.type = "text";
        button.innerHTML = '<i data-lucide="eye-off"></i>';
        button.setAttribute("aria-label", "Скрыть пароль");
    } else {
        password.type = "password";
        button.innerHTML = '<i data-lucide="eye"></i>';
        button.setAttribute("aria-label", "Показать пароль");
    }

    if (window.lucide) {
        lucide.createIcons();
    }
}


if (loginForm) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        hideError();

        const button = loginForm.querySelector('button[type="submit"]');
        button.disabled = true;

        const data = {
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value
        };

        try {
            const response = await apiRequest("/login", "POST", data);

            saveToken(response.access_token);

            window.location.href = "/";

        } catch (error) {
            showError(error.message);
        } finally {
            button.disabled = false;
        }
    });
}


if (registerForm) {
    const params = new URLSearchParams(window.location.search);

    if (params.get("role") === "owner") {
        document.querySelector('input[value="owner"]').checked = true;
    }

    registerForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        hideError();

        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirm-password").value;

        if (password !== confirmPassword) {
            showError("Пароли не совпадают");
            return;
        }

        const button = registerForm.querySelector('button[type="submit"]');
        button.disabled = true;

        const data = {
            username: document.getElementById("username").value.trim(),
            email: document.getElementById("email").value.trim(),
            password: password,
            role: document.querySelector('input[name="role"]:checked').value
        };

        try {
            const response = await apiRequest("/register", "POST", data);

            saveToken(response.access_token);

            window.location.href = "/";

        } catch (error) {
            showError(error.message);
        } finally {
            button.disabled = false;
        }
    });
}


if (window.lucide) {
    lucide.createIcons();
}