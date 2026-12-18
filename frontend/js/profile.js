async function setupMatchingProfile() {
    const form = document.getElementById("matching-form");

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        const data = Object.fromEntries(new FormData(form));

        data.smoking = data.smoking === "true";
        data.pets = data.pets === "true";
        data.cleanliness = Number(data.cleanliness);

        try {
            await apiRequest("/matching/profile", "PUT", data);

            showNotification("Анкета успешно сохранена");

        } catch (error) {
            showNotification(error.message, true);
        }
    });

    try {
        const profile = await apiRequest("/matching/profile");

        fillForm(form, profile);

    } catch (error) {
        if (error.message !== "Анкета не заполнена") {
            showNotification(error.message, true);
        }
    }
}


async function cancelApplication(id) {
    if (!confirm("Вы уверены, что хотите отменить заявку?")) {
        return;
    }

    try {
        await apiRequest(`/applications/${id}/cancel`, "PATCH");

        showNotification("Заявка отменена");

        await loadApplications();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function createApplicationCard(application) {
    const card = document.createElement("div");

    card.className = "application-card";

    let flat = null;

    try {
        flat = await apiRequest(`/flats/${application.flat_id}`);
    } catch (error) {
        console.error(error);
    }

    const date = new Date(application.created_at)
        .toLocaleDateString("ru-RU");

    card.innerHTML = `
        <div class="application-header">

            <h3 class="application-title"></h3>

            <span class="status-badge status-${application.status}">
                ${getStatusName(application.status)}
            </span>

        </div>

        <p class="application-address"></p>

        <p>Дата подачи: ${date}</p>

        <p class="application-message"></p>

        <div class="application-actions"></div>
    `;

    const title = card.querySelector(".application-title");

    if (flat) {
        const link = document.createElement("a");

        link.href = `/static/flat.html?id=${flat.id}`;
        link.textContent = flat.title;

        title.appendChild(link);

        card.querySelector(".application-address").textContent =
            `${flat.city}, ${flat.address} · ${formatPrice(flat.price)} / месяц`;

    } else {
        title.textContent = `Объявление №${application.flat_id}`;
    }

    if (application.message) {
        card.querySelector(".application-message").textContent =
            `Ваше сообщение: ${application.message}`;
    }

    const actions = card.querySelector(".application-actions");

    if (application.status === "pending") {
        actions.innerHTML = `
            <button class="btn btn-danger">
                <i data-lucide="x"></i>
                Отменить заявку
            </button>
        `;

        actions.querySelector("button").onclick = () => {
            cancelApplication(application.id);
        };
    }

    if (application.status === "accepted") {
        actions.innerHTML = `
            <button class="btn btn-primary">
                <i data-lucide="file-down"></i>
                Скачать договор
            </button>
        `;

        actions.querySelector("button").onclick = () => {
            downloadContract(application.id);
        };
    }

    return card;
}


async function loadApplications() {
    const list = document.getElementById("applications-list");

    try {
        const applications = await apiRequest("/applications/my");

        if (applications.length === 0) {
            list.innerHTML = `
                <div class="catalog-empty">

                    <i data-lucide="clipboard-list"></i>

                    <h3>Заявок пока нет</h3>

                    <p>
                        Найдите подходящую квартиру
                        и отправьте первую заявку
                    </p>

                    <a href="/static/catalog.html" class="btn btn-primary">
                        Перейти в каталог
                    </a>

                </div>
            `;

            updateIcons();
            return;
        }

        const cards = await Promise.all(
            applications.map(createApplicationCard)
        );

        list.replaceChildren(...cards);

        updateIcons();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function initProfile() {
    const user = await loadUserInfo("tenant");

    if (!user) {
        return;
    }

    setupTabs();

    await Promise.all([
        setupPersonalData(),
        setupMatchingProfile(),
        loadApplications()
    ]);

    updateIcons();
}


initProfile();