let ownerFlats = [];
let editingFlatId = null;

const flatForm = document.getElementById("flat-form");
const sharedRentSelect = document.getElementById("shared-rent-select");


async function loadPersonalForm() {
    const response = await fetch("/static/profile.html");

    const html = await response.text();

    const documentPage = new DOMParser().parseFromString(
        html,
        "text/html"
    );

    const personal = documentPage.getElementById("personal");

    personal.hidden = true;

    document.getElementById("personal-container").appendChild(personal);

    await setupPersonalData();
}


function toggleNeighborSection() {
    document.getElementById("neighbor-section").hidden =
        sharedRentSelect.value !== "true";
}


sharedRentSelect.addEventListener("change", toggleNeighborSection);


document.getElementById("photos").addEventListener("change", function () {
    const preview = document.getElementById("photo-preview");

    preview.replaceChildren();

    for (const file of this.files) {
        const image = document.createElement("img");

        const url = URL.createObjectURL(file);

        image.src = url;
        image.alt = "Предпросмотр";

        image.onload = () => URL.revokeObjectURL(url);
        image.onerror = () => URL.revokeObjectURL(url);

        preview.appendChild(image);
    }
});


function resetFlatForm() {
    editingFlatId = null;

    flatForm.reset();

    document.getElementById("editor-title").textContent =
        "Добавить квартиру";

    document.getElementById("photo-preview").replaceChildren();

    toggleNeighborSection();
}


async function editFlat(id) {
    const flat = ownerFlats.find(item => item.id === id);

    if (!flat) {
        return;
    }

    resetFlatForm();

    editingFlatId = id;

    fillForm(flatForm, flat);

    document.getElementById("editor-title").textContent =
        "Редактирование квартиры";

    toggleNeighborSection();

    if (flat.shared_rent) {
        try {
            const profile = await apiRequest(`/matching/flats/${id}`);

            fillForm(flatForm, profile);

        } catch (error) {
            showNotification(error.message, true);
        }
    }

    switchTab("create-flat");

    window.scrollTo({ top: 0, behavior: "smooth" });
}


async function deleteOwnerFlat(id) {
    if (!confirm("Удалить объявление и связанные с ним заявки?")) {
        return;
    }

    try {
        await apiRequest(`/flats/${id}`, "DELETE");

        showNotification("Объявление удалено");

        await loadOwnerFlats();
        await loadReceivedApplications();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function createOwnerFlatCard(flat) {
    const card = document.createElement("article");

    card.className = "owner-flat";

    card.innerHTML = `
        <div class="owner-flat-image">
            <i data-lucide="building-2"></i>
        </div>

        <div class="owner-flat-content">

            <h3></h3>

            <p class="owner-address"></p>

            <strong>${formatPrice(flat.price)} / месяц</strong>

            <span class="status-badge status-${flat.status}">
                ${getStatusName(flat.status)}
            </span>

            <div class="application-actions">

                <button class="btn btn-secondary edit-button">
                    <i data-lucide="pencil"></i>
                    Изменить
                </button>

                <button class="btn btn-danger delete-button">
                    <i data-lucide="trash-2"></i>
                    Удалить
                </button>

            </div>

        </div>
    `;

    card.querySelector("h3").textContent = flat.title;

    card.querySelector(".owner-address").textContent =
        `${flat.city}, ${flat.address}`;

    card.querySelector(".edit-button").onclick = () => editFlat(flat.id);

    card.querySelector(".delete-button").onclick = () => {
        deleteOwnerFlat(flat.id);
    };

    if (flat.rejection_reason) {
        const reason = document.createElement("div");

        reason.className = "rejection-reason";

        reason.textContent =
            `Причина отклонения: ${flat.rejection_reason}`;

        card.querySelector(".owner-flat-content").appendChild(reason);
    }

    if (flat.status === "verified") {
        try {
            const photos = await apiRequest(`/flats/my/${flat.id}/photos`);

            if (photos.length > 0) {
                const image = document.createElement("img");

                image.src = photos[0].url;
                image.alt = flat.title;

                image.onload = function () {
                    card.querySelector(".owner-flat-image")
                        .replaceChildren(image);
                };
            }

        } catch (error) {
            console.error(error);
        }
    }

    return card;
}


async function loadOwnerFlats() {
    const list = document.getElementById("owner-flats-list");

    try {
        ownerFlats = await apiRequest("/flats/my");

        ownerFlats.sort((a, b) => b.id - a.id);

        if (ownerFlats.length === 0) {
            list.innerHTML = `
                <div class="catalog-empty">

                    <i data-lucide="building-2"></i>

                    <h3>У вас пока нет объявлений</h3>

                    <p>Разместите свою первую квартиру</p>

                    <button class="btn btn-primary"
                            onclick="resetFlatForm(); switchTab('create-flat')">
                        Добавить квартиру
                    </button>

                </div>
            `;

            updateIcons();
            return;
        }

        const cards = await Promise.all(
            ownerFlats.map(createOwnerFlatCard)
        );

        list.replaceChildren(...cards);

        updateIcons();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function uploadFlatPhotos(flatId) {
    const input = document.getElementById("photos");

    for (const file of input.files) {
        const data = new FormData();

        data.append("file", file);

        await apiRequest(`/flats/${flatId}/photos`, "POST", data);
    }

    input.value = "";
}


async function uploadFlatDocuments(flatId) {
    const passport = document.getElementById("passport").files[0];
    const egrn = document.getElementById("egrn").files[0];

    const data = new FormData();

    data.append("passport", passport);
    data.append("egrn", egrn);

    await apiRequest(`/flats/${flatId}/documents`, "POST", data);
}


flatForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const publish = event.submitter.value === "publish";

    const formData = new FormData(flatForm);

    const data = {
        title: formData.get("title").trim(),
        city: formData.get("city").trim(),
        address: formData.get("address").trim(),
        price: Number(formData.get("price")),
        square: Number(formData.get("square")),
        rooms: Number(formData.get("rooms")),
        floor: Number(formData.get("floor")),
        total_floors: Number(formData.get("total_floors")),
        description: formData.get("description"),
        shared_rent: formData.get("shared_rent") === "true"
    };

    if (data.floor > data.total_floors) {
        showNotification(
            "Этаж квартиры превышает количество этажей в доме",
            true
        );
        return;
    }

    if (publish) {
        const passport = document.getElementById("passport").files[0];
        const egrn = document.getElementById("egrn").files[0];

        if (!passport || !egrn) {
            showNotification("Загрузите паспорт и выписку ЕГРН", true);
            return;
        }
    }

    const buttons = flatForm.querySelectorAll('button[type="submit"]');

    buttons.forEach(button => button.disabled = true);

    try {
        let flat;

        if (editingFlatId) {
            flat = await apiRequest(
                `/flats/${editingFlatId}`,
                "PUT",
                data
            );
        } else {
            flat = await apiRequest("/flats", "POST", data);
            editingFlatId = flat.id;
        }

        if (data.shared_rent) {
            const profile = {
                sleep_schedule: formData.get("sleep_schedule"),
                smoking: formData.get("smoking") === "true",
                pets: formData.get("pets") === "true",
                cleanliness: Number(formData.get("cleanliness")),
                guests: formData.get("guests"),
                noise: formData.get("noise")
            };

            await apiRequest(
                `/matching/flats/${flat.id}`,
                "PUT",
                profile
            );
        }

        await uploadFlatPhotos(flat.id);

        if (publish) {
            await uploadFlatDocuments(flat.id);

            showNotification("Объявление отправлено на проверку");
        } else {
            showNotification("Черновик сохранён");
        }

        resetFlatForm();

        await loadOwnerFlats();

        switchTab("my-flats");

        window.scrollTo({ top: 0, behavior: "smooth" });

    } catch (error) {
        showNotification(error.message, true);

    } finally {
        buttons.forEach(button => button.disabled = false);
    }
});


async function processApplication(id, action) {
    const question = action === "accept"
        ? "Принять заявку? Остальные ожидающие заявки будут отклонены."
        : "Отклонить заявку?";

    if (!confirm(question)) {
        return;
    }

    try {
        const result = await apiRequest(
            `/applications/${id}/${action}`,
            "PATCH"
        );

        showNotification(result.message);

        await loadReceivedApplications();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function loadReceivedApplications() {
    const list = document.getElementById("received-list");

    try {
        const applications = await apiRequest("/applications/received");

        if (applications.length === 0) {
            list.innerHTML = `
                <div class="catalog-empty">

                    <i data-lucide="inbox"></i>

                    <h3>Входящих заявок пока нет</h3>

                    <p>Здесь появятся заявки от арендаторов</p>

                </div>
            `;

            updateIcons();
            return;
        }

        list.replaceChildren();

        for (const application of applications) {
            const flat = ownerFlats.find(
                item => item.id === application.flat_id
            );

            const date = new Date(application.created_at)
                .toLocaleDateString("ru-RU");

            const card = document.createElement("div");

            card.className = "application-card";

            card.innerHTML = `
                <div class="application-header">

                    <h3></h3>

                    <span class="status-badge status-${application.status}">
                        ${getStatusName(application.status)}
                    </span>

                </div>

                <p class="tenant-name"></p>

                <p>Дата подачи: ${date}</p>

                <p class="application-message"></p>

                <div class="application-actions"></div>
            `;

            card.querySelector("h3").textContent =
                flat ? flat.title : `Квартира №${application.flat_id}`;

            card.querySelector(".application-message").textContent =
                application.message || "Без сообщения";
            card.querySelector(".tenant-name").textContent =
                `Арендатор: ${application.tenant_name}`;
            const actions = card.querySelector(".application-actions");

            if (application.status === "pending") {
                actions.innerHTML = `
                    <button class="btn btn-primary accept">
                        <i data-lucide="check"></i>
                        Принять
                    </button>

                    <button class="btn btn-danger reject">
                        <i data-lucide="x"></i>
                        Отклонить
                    </button>
                `;

                actions.querySelector(".accept").onclick = () => {
                    processApplication(application.id, "accept");
                };

                actions.querySelector(".reject").onclick = () => {
                    processApplication(application.id, "reject");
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

            list.appendChild(card);
        }

        updateIcons();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function initOwner() {
    const user = await loadUserInfo("owner");

    if (!user) {
        return;
    }

    await loadPersonalForm();

    setupTabs();

    document.querySelector('[data-tab="create-flat"]')
        .addEventListener("click", resetFlatForm);

    await loadOwnerFlats();
    await loadReceivedApplications();

    updateIcons();
}


initOwner();