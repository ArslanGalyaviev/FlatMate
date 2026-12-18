function updateIcons() {
    if (window.lucide) {
        lucide.createIcons();
    }
}


async function updateHeader() {
    if (!isLoggedIn()) {
        return;
    }

    try {
        const user = await getCurrentUser();

        let page = "profile.html";

        if (user.role === "owner") {
            page = "owner.html";
        }

        if (user.role === "admin") {
            page = "admin.html";
        }

        const actions = document.getElementById("header-actions");

        actions.innerHTML = `
            <a href="/static/${page}" class="btn btn-primary">
                <i data-lucide="user"></i>
                Кабинет
            </a>

            <button class="btn btn-light" onclick="logout()">
                Выйти
            </button>
        `;

        updateIcons();

    } catch (error) {
        console.error(error);
    }
}


function setupSearch() {
    const form = document.getElementById("search-form");

    if (!form) {
        return;
    }

    form.addEventListener("submit", function (event) {
        event.preventDefault();

        const params = new URLSearchParams();

        const city = document.getElementById("city").value.trim();
        const rooms = document.getElementById("rooms").value;
        const maxPrice = document.getElementById("max-price").value;
        const sharedRent = document.getElementById("shared-rent").checked;

        if (city) {
            params.set("city", city);
        }

        if (rooms !== "") {
            params.set("rooms", rooms);
        }

        if (maxPrice) {
            params.set("max_price", maxPrice);
        }

        if (sharedRent) {
            params.set("shared_rent", "true");
        }

        window.location.href = `/static/catalog.html?${params}`;
    });
}


async function createFlatCard(flat) {
    const card = document.createElement("a");

    card.className = "flat-card";
    card.href = `/static/flat.html?id=${flat.id}`;

    const rooms = flat.rooms === 0
        ? "Студия"
        : `${flat.rooms}-комн.`;

    card.innerHTML = `
        <div class="flat-image">
            <span>Нет фотографии</span>

            <div class="verified-badge">
                <i data-lucide="badge-check"></i>
                Проверено
            </div>
            ${flat.shared_rent ? `
    <div class="shared-badge">
        <i data-lucide="users"></i>
        Совместная аренда
    </div>
` : ""}
        </div>

        <div class="flat-content">

            <div class="flat-price">
                ${formatPrice(flat.price)}
                <span>/ месяц</span>
            </div>

            <h3 class="flat-title"></h3>

            <div class="flat-address">
                <i data-lucide="map-pin"></i>
                <span></span>
            </div>

            <div class="flat-details">
                <span>${rooms}</span>
                <span>${flat.square} м²</span>
                <span>${flat.floor ? flat.floor + " этаж" : ""}</span>
            </div>

        </div>
    `;

    card.querySelector(".flat-title").textContent = flat.title;

    card.querySelector(".flat-address span").textContent =
        `${flat.city}, ${flat.address}`;

    try {
        const photos = await apiRequest(`/flats/${flat.id}/photos`);

        if (photos.length > 0) {
            const image = document.createElement("img");

            image.src = photos[0].url;
            image.alt = flat.title;
            image.loading = "lazy";

            image.onerror = function () {
                image.remove();
            };

            card.querySelector(".flat-image").prepend(image);
        }

    } catch (error) {
        console.error(error);
    }

    return card;
}


async function loadLatestFlats() {
    const grid = document.getElementById("flats-grid");

    if (!grid) {
        return;
    }

    try {
        const flats = await apiRequest("/flats");

        if (flats.length === 0) {
            grid.innerHTML = `
                <p class="empty-state">
                    Пока нет опубликованных объявлений
                </p>
            `;
            return;
        }

        const cards = await Promise.all(
            flats.slice(0, 6).map(createFlatCard)
        );

        grid.replaceChildren(...cards);

        updateIcons();

    } catch (error) {
        grid.innerHTML = `
            <p class="empty-state">
                Не удалось загрузить объявления
            </p>
        `;

        console.error(error);
    }
}


updateIcons();
updateHeader();
setupSearch();
loadLatestFlats();