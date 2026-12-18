async function apiRequest(url, method = "GET", data = null) {
    const token = localStorage.getItem("token");

    const options = {
        method: method,
        headers: {}
    };

    if (token) {
        options.headers["Authorization"] = `Bearer ${token}`;
    }

    if (data instanceof FormData) {
        options.body = data;
    } else if (data !== null) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);

    if (!response.ok) {
        const error = await response.json();

        if (Array.isArray(error.detail)) {
            throw new Error("Проверьте правильность заполнения полей");
        }

        throw new Error(error.detail || "Ошибка сервера");
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}


function saveToken(token) {
    localStorage.setItem("token", token);
}


function logout() {
    localStorage.removeItem("token");
    window.location.href = "/";
}


function isLoggedIn() {
    return Boolean(localStorage.getItem("token"));
}


async function getCurrentUser() {
    if (!isLoggedIn()) {
        return null;
    }

    return await apiRequest("/me");
}


function formatPrice(price) {
    return new Intl.NumberFormat("ru-RU").format(price) + " ₽";
}