async function verifyFlat(id) {
    if (!confirm("Подтвердить документы и опубликовать объявление?")) {
        return;
    }

    try {
        await apiRequest(`/admin/flats/${id}/verify`, "PATCH");

        showNotification("Объявление опубликовано");

        await loadPendingFlats();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function rejectFlat(id, reason) {
    if (!reason.trim()) {
        showNotification("Укажите причину отклонения", true);
        return;
    }

    try {
        const params = new URLSearchParams({
            reason: reason.trim()
        });

        await apiRequest(
            `/admin/flats/${id}/reject?${params}`,
            "PATCH"
        );

        showNotification("Объявление отклонено");

        await loadPendingFlats();

    } catch (error) {
        showNotification(error.message, true);
    }
}


async function loadDocuments(flatId, container, verifyButton) {
    try {
        const documents = await apiRequest(
            `/admin/flats/${flatId}/documents`
        );

        container.replaceChildren();

        const names = {
            passport: "Паспорт собственника",
            egrn: "Выписка ЕГРН"
        };

        if (documents.length === 0) {
            container.textContent = "Документы не загружены";
            return;
        }

        for (const documentData of documents) {
            const link = document.createElement("a");

            link.className = "document-item";
            link.href = documentData.url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            link.innerHTML = `
                <i data-lucide="file-text"></i>
                <span></span>
                <i data-lucide="external-link"></i>
            `;

            link.querySelector("span").textContent =
                names[documentData.document_type] || "Документ";

            container.appendChild(link);
        }

        const hasPassport = documents.some(
            item => item.document_type === "passport"
        );

        const hasEgrn = documents.some(
            item => item.document_type === "egrn"
        );

        verifyButton.disabled = !(hasPassport && hasEgrn);

    } catch (error) {
        container.textContent = "Не удалось загрузить документы";
    }
}


async function createAdminCard(flat) {
    const card = document.createElement("article");

    card.className = "admin-card";

    card.innerHTML = `
        <div class="application-header">

            <h3></h3>

            <span class="status-badge status-pending">
                На проверке
            </span>

        </div>

        <p class="admin-card-address"></p>

        <div class="admin-properties">

            <span>
                <i data-lucide="wallet"></i>
                ${formatPrice(flat.price)}
            </span>

            <span>
                <i data-lucide="maximize"></i>
                ${flat.square} м²
            </span>

            <span>
                <i data-lucide="door-open"></i>
                ${flat.rooms === 0 ? "Студия" : flat.rooms + "-комн."}
            </span>

            <span>
                <i data-lucide="user"></i>
                Собственник №${flat.owner_id}
            </span>

        </div>

        <p class="admin-description"></p>

        <div class="admin-documents">

            <h4>Документы собственника</h4>

            <div class="document-list">
                Загрузка документов...
            </div>

        </div>

        <div class="admin-actions">

            <button class="btn btn-primary verify-button" disabled>
                <i data-lucide="check"></i>
                Подтвердить
            </button>

            <button class="btn btn-danger reject-button">
                <i data-lucide="x"></i>
                Отклонить
            </button>

        </div>

        <form class="reject-form" hidden>

            <textarea
                placeholder="Укажите причину отклонения объявления"
                maxlength="500"
                required
            ></textarea>

            <button type="submit" class="btn btn-danger">
                Подтвердить отклонение
            </button>

        </form>
    `;

    card.querySelector("h3").textContent = flat.title;

    card.querySelector(".admin-card-address").textContent =
        `${flat.city}, ${flat.address}`;

    card.querySelector(".admin-description").textContent =
        flat.description || "Описание отсутствует";

    const verifyButton = card.querySelector(".verify-button");
    const rejectButton = card.querySelector(".reject-button");
    const rejectForm = card.querySelector(".reject-form");

    verifyButton.onclick = () => verifyFlat(flat.id);

    rejectButton.onclick = () => {
        rejectForm.hidden = !rejectForm.hidden;
    };

    rejectForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const reason = rejectForm.querySelector("textarea").value;

        await rejectFlat(flat.id, reason);
    });

    await loadDocuments(
        flat.id,
        card.querySelector(".document-list"),
        verifyButton
    );

    return card;
}


async function loadPendingFlats() {
    const list = document.getElementById("pending-list");
    const count = document.getElementById("pending-count");

    try {
        const flats = await apiRequest("/admin/flats");

        count.textContent = `Ожидают проверки: ${flats.length}`;

        if (flats.length === 0) {
            list.innerHTML = `
                <div class="catalog-empty">

                    <i data-lucide="circle-check-big"></i>

                    <h3>Все объявления проверены</h3>

                    <p>
                        Новых заявок на верификацию пока нет
                    </p>

                </div>
            `;

            updateIcons();
            return;
        }

        const cards = await Promise.all(
            flats.map(createAdminCard)
        );

        list.replaceChildren(...cards);

        updateIcons();

    } catch (error) {
        count.textContent = "Ошибка загрузки";

        showNotification(error.message, true);
    }
}


async function initAdmin() {
    const user = await loadUserInfo("admin");

    if (!user) {
        return;
    }

    document.getElementById("refresh-button")
        .addEventListener("click", loadPendingFlats);

    await loadPendingFlats();
}


initAdmin();