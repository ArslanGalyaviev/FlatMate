let notificationTimer;


function showNotification(message, isError = false) {
    const notification = document.getElementById("notification");

    notification.textContent = message;
    notification.classList.toggle("error", isError);
    notification.hidden = false;

    clearTimeout(notificationTimer);

    notificationTimer = setTimeout(() => {
        notification.hidden = true;
    }, 4000);
}


function switchTab(tab) {
    const target = document.getElementById(tab);

    if (!target || !target.classList.contains("dashboard-panel")) {
        return;
    }

    document.querySelectorAll(".dashboard-panel").forEach(panel => {
        panel.hidden = panel.id !== tab;
    });

    document.querySelectorAll(".menu-item[data-tab]").forEach(button => {
        button.classList.toggle("active", button.dataset.tab === tab);
    });

    history.replaceState(null, "", `#${tab}`);
}


function setupTabs() {
    document.querySelectorAll(".menu-item[data-tab]").forEach(button => {
        button.addEventListener("click", () => {
            switchTab(button.dataset.tab);
        });
    });

    const tab = window.location.hash.slice(1);

    if (tab) {
        switchTab(tab);
    }
}


async function loadUserInfo(requiredRole) {
    if (!isLoggedIn()) {
        window.location.href = "/static/login.html";
        return null;
    }

    try {
        const user = await getCurrentUser();

        if (user.role !== requiredRole) {
            window.location.href = "/";
            return null;
        }

        document.getElementById("user-name").textContent = user.username;
        document.getElementById("user-email").textContent = user.email;

        document.getElementById("user-avatar").textContent =
            user.username[0].toUpperCase();

        return user;

    } catch (error) {
        showNotification(error.message, true);
        return null;
    }
}


function fillForm(form, data) {
    for (const [key, value] of Object.entries(data)) {
        const field = form.elements.namedItem(key);

        if (field && value !== null) {
            field.value = value;
        }
    }
}


async function setupPersonalData() {
    const form = document.getElementById("personal-form");

    if (!form) {
        return;
    }

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        const data = Object.fromEntries(new FormData(form));

        try {
            await apiRequest("/me/personal", "PUT", data);

            showNotification("Личные данные сохранены");

        } catch (error) {
            showNotification(error.message, true);
        }
    });

    try {
        const data = await apiRequest("/me/personal");

        fillForm(form, data);

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function downloadContract(applicationId) {
    try {
        const token = localStorage.getItem("token");

        const response = await fetch(`/contracts/${applicationId}`, {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail);
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;
        link.download = `FlatMate_contract_${applicationId}.pdf`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 1000);

        showNotification("Договор сформирован");

    } catch (error) {
        showNotification(error.message, true);
    }
}


function getStatusName(status) {
    const statuses = {
        pending: "На рассмотрении",
        accepted: "Принята",
        rejected: "Отклонена",
        cancelled: "Отменена",
        verified: "Проверено",
        draft: "Черновик"
    };

    return statuses[status] || status;
}