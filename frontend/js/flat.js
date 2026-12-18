const flatId = Number(
    new URLSearchParams(window.location.search).get("id")
);


async function loadPhotos() {
    const photos = await apiRequest(`/flats/${flatId}/photos`);

    if (photos.length === 0) {
        return;
    }

    const mainPhoto = document.getElementById("main-photo");
    const noPhoto = document.getElementById("no-photo");
    const thumbnails = document.getElementById("photo-thumbnails");

    mainPhoto.onload = function () {
        mainPhoto.hidden = false;
        noPhoto.hidden = true;
    };

    mainPhoto.onerror = function () {
        mainPhoto.hidden = true;
        noPhoto.hidden = false;
    };

    mainPhoto.src = photos[0].url;

    if (photos.length > 1) {
        for (const photo of photos) {
            const image = document.createElement("img");

            image.src = photo.url;
            image.alt = "Фотография квартиры";

            image.onclick = function () {
                mainPhoto.src = photo.url;
            };

            thumbnails.appendChild(image);
        }
    }
}


function showApplicationStatus(message) {
    const block = document.getElementById("application-block");

    block.innerHTML = `
        <div class="application-success">
            <i data-lucide="circle-check"></i>
            <span></span>
        </div>
    `;

    block.querySelector("span").textContent = message;

    updateIcons();
}


async function setupApplication(user) {
    const block = document.getElementById("application-block");

    if (!user) {
        block.innerHTML = `
            <p class="sidebar-description">
                Войдите в аккаунт, чтобы отправить
                заявку собственнику.
            </p>

            <a href="/static/login.html" class="btn btn-primary">
                Войти в аккаунт
            </a>
        `;

        return;
    }

    if (user.role !== "tenant") {
        block.innerHTML = `
            <p class="sidebar-description">
                Отправлять заявки могут только арендаторы.
            </p>
        `;

        return;
    }

    const applications = await apiRequest("/applications/my");

    const existing = applications.find(application =>
        application.flat_id === flatId &&
        ["pending", "accepted"].includes(application.status)
    );

    if (existing) {
        if (existing.status === "accepted") {
            showApplicationStatus("Ваша заявка принята");
        } else {
            showApplicationStatus("Заявка на рассмотрении");
        }

        return;
    }

    block.innerHTML = `
        <form id="application-form">

            <label for="message">
                Сообщение собственнику
            </label>

            <textarea
                id="message"
                maxlength="1000"
                placeholder="Здравствуйте! Меня заинтересовала ваша квартира..."
            ></textarea>

            <div class="form-error" id="application-error"></div>

            <button type="submit" class="btn btn-primary">
                <i data-lucide="send"></i>
                Отправить заявку
            </button>

        </form>
    `;

    updateIcons();

    const form = document.getElementById("application-form");

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        const button = form.querySelector("button");
        const message = document.getElementById("message").value.trim();
        const errorBlock = document.getElementById("application-error");

        button.disabled = true;

        try {
            await apiRequest(
                `/applications/flats/${flatId}`,
                "POST",
                { message: message }
            );

            showApplicationStatus("Заявка успешно отправлена");

        } catch (error) {
            errorBlock.textContent = error.message;
            errorBlock.classList.add("visible");
            button.disabled = false;
        }
    });
}


async function loadMatching(user, flat) {
    if (!flat.shared_rent) {
        return;
    }

    const block = document.getElementById("matching-block");
    const content = document.getElementById("matching-content");

    block.hidden = false;

    if (!user) {
        content.innerHTML = `
            <p class="sidebar-description">
                Войдите в аккаунт, чтобы узнать
                совместимость с будущим соседом.
            </p>

            <a href="/static/login.html" class="btn btn-primary">
                Войти
            </a>
        `;

        return;
    }

    if (user.role !== "tenant") {
        block.hidden = true;
        return;
    }

    try {
        const result = await apiRequest(`/matching/flats/${flatId}/score`);

        content.innerHTML = `
            <div class="matching-score">${result.score}%</div>

            <div class="matching-progress">
                <div style="width: ${result.score}%"></div>
            </div>

            <p class="sidebar-description" id="matching-description"></p>

            <ul class="mismatch-list" id="mismatch-list"></ul>
        `;

        const description = document.getElementById("matching-description");
        const list = document.getElementById("mismatch-list");

        if (result.score === 100) {
            description.textContent = "Ваши привычки полностью совпадают!";
        } else {
            description.textContent = "Различия в ваших привычках";
        }

        for (const mismatch of result.mismatches) {
            const item = document.createElement("li");

            item.textContent = mismatch;

            list.appendChild(item);
        }

        let color = "#0d9488";

        if (result.score < 50) {
            color = "#dc2626";
        } else if (result.score < 75) {
            color = "#d97706";
        }

        content.querySelector(".matching-score").style.color = color;

        content.querySelector(".matching-progress div")
            .style.background = color;

    } catch (error) {
        if (error.message === "Сначала заполните анкету") {
            content.innerHTML = `
                <p class="sidebar-description">
                    Заполните анкету, чтобы узнать,
                    насколько вам подходит будущий сосед.
                </p>

                <a href="/static/profile.html#matching" class="btn btn-primary">
                    Заполнить анкету
                </a>
            `;
        } else {
            content.textContent = error.message;
        }
    }
}


async function loadFlat() {
    try {
        if (!Number.isInteger(flatId) || flatId <= 0) {
            throw new Error("Некорректный номер квартиры");
        }

        const flat = await apiRequest(`/flats/${flatId}`);

        document.title = `${flat.title} — FlatMate`;

        document.getElementById("flat-title").textContent = flat.title;

        document.getElementById("flat-address").textContent =
            `${flat.city}, ${flat.address}`;

        document.getElementById("flat-square").textContent =
            `${flat.square} м²`;

        document.getElementById("flat-rooms").textContent =
            flat.rooms === 0 ? "Студия" : flat.rooms;

        document.getElementById("flat-floor").textContent =
            flat.floor && flat.total_floors
                ? `${flat.floor} из ${flat.total_floors}`
                : flat.floor || "Не указан";

        document.getElementById("flat-description").textContent =
            flat.description || "Описание отсутствует";

        document.getElementById("flat-price").textContent =
            formatPrice(flat.price);

        document.getElementById("rent-type").textContent =
            flat.shared_rent
                ? "Совместная аренда"
                : "Квартира целиком";

        document.getElementById("flat-layout").hidden = false;

        loadPhotos().catch(console.error);

        let user = null;

        try {
            user = await getCurrentUser();
        } catch (error) {
            console.error(error);
        }

        setupApplication(user).catch(error => {
            document.getElementById("application-block").textContent =
                error.message;
        });

        await loadMatching(user, flat);

        updateIcons();

    } catch (error) {
        document.getElementById("flat-title").textContent = error.message;
    }
}


loadFlat();