const filtersForm = document.getElementById("filters-form");
const catalogGrid = document.getElementById("catalog-grid");
const resultsCount = document.getElementById("results-count");
const sortSelect = document.getElementById("sort");

let availableFlats = [];
let renderNumber = 0;


function loadFilters() {
    const params = new URLSearchParams(window.location.search);

    for (const [key, value] of params) {
        const field = filtersForm.elements.namedItem(key);

        if (!field) {
            continue;
        }

        if (key === "shared_rent") {
            field.checked = value === "true";
        } else {
            field.value = value;
        }
    }

    const sort = params.get("sort");

    if (sort) {
        sortSelect.value = sort;
    }
}


function getFilters() {
    const formData = new FormData(filtersForm);
    const params = new URLSearchParams();

    for (const [key, value] of formData) {
        if (value.trim() !== "") {
            params.set(key, value.trim());
        }
    }

    return params;
}


function updateUrl() {
    const params = getFilters();

    if (sortSelect.value !== "new") {
        params.set("sort", sortSelect.value);
    }

    const url = new URL(window.location.href);

    url.search = params.toString();

    window.history.replaceState(null, "", url);
}


function sortFlats(flats) {
    const sorted = [...flats];

    switch (sortSelect.value) {
        case "cheap":
            sorted.sort((a, b) => a.price - b.price);
            break;

        case "expensive":
            sorted.sort((a, b) => b.price - a.price);
            break;

        case "large":
            sorted.sort((a, b) => b.square - a.square);
            break;

        default:
            sorted.sort((a, b) => b.id - a.id);
    }

    return sorted;
}


function resetFilters() {
    filtersForm.reset();
    sortSelect.value = "new";

    updateUrl();
    loadCatalog();
}


function showEmptyCatalog() {
    catalogGrid.innerHTML = `
        <div class="catalog-empty">

            <i data-lucide="search-x"></i>

            <h3>Квартиры не найдены</h3>

            <p>
                Попробуйте изменить параметры поиска
                или сбросить фильтры
            </p>

            <button class="btn btn-primary" onclick="resetFilters()">
                Сбросить фильтры
            </button>

        </div>
    `;

    updateIcons();
}


async function renderCatalog() {
    const currentRender = ++renderNumber;

    const flats = sortFlats(availableFlats);

    resultsCount.textContent = `Найдено квартир: ${flats.length}`;

    if (flats.length === 0) {
        showEmptyCatalog();
        return;
    }

    const cards = await Promise.all(
        flats.map(createFlatCard)
    );

    if (currentRender !== renderNumber) {
        return;
    }

    catalogGrid.replaceChildren(...cards);

    updateIcons();
}


let requestNumber = 0;


async function loadCatalog() {
    const sharedRent = filtersForm.elements.shared_rent.checked;
    document.getElementById("nav-rent").classList.toggle("accent", !sharedRent);
    document.getElementById("nav-shared").classList.toggle("accent", sharedRent);

    const title = document.querySelector(".page-heading h1");
    const description = document.querySelector(".page-heading p");
    const breadcrumb = document.querySelector(".breadcrumbs span");

    if (sharedRent) {
        title.textContent = "Совместная аренда";
        description.textContent = "Найдите жильё с подходящими вам соседями";
        breadcrumb.textContent = "Найти соседа";
    } else {
        title.textContent = "Аренда квартир";
        description.textContent = "Найдите жильё, которое подходит именно вам";
        breadcrumb.textContent = "Каталог квартир";
    }

    const currentRequest = ++requestNumber;

    renderNumber++;
    sortSelect.disabled = true;

    const params = getFilters();

    resultsCount.textContent = "Поиск квартир...";

    catalogGrid.innerHTML = `
        <p class="empty-state">Загружаем объявления...</p>
    `;

    try {
        const flats = await apiRequest(`/flats?${params}`);

        if (currentRequest !== requestNumber) {
            return;
        }

        availableFlats = flats;

        await renderCatalog();

    } catch (error) {
        if (currentRequest !== requestNumber) {
            return;
        }

        availableFlats = [];

        resultsCount.textContent = "Ошибка загрузки";

        catalogGrid.innerHTML = `
            <div class="catalog-empty">
                <i data-lucide="circle-alert"></i>

                <h3>Не удалось загрузить квартиры</h3>

                <p>Попробуйте повторить запрос</p>

                <button class="btn btn-primary" onclick="loadCatalog()">
                    Повторить
                </button>
            </div>
        `;

        updateIcons();

        console.error(error);

    } finally {
        if (currentRequest === requestNumber) {
            sortSelect.disabled = false;
        }
    }
}


filtersForm.addEventListener("submit", function (event) {
    event.preventDefault();

    const minPrice = filtersForm.elements.min_price.value;
    const maxPrice = filtersForm.elements.max_price.value;

    if (minPrice && maxPrice && Number(minPrice) > Number(maxPrice)) {
        alert("Минимальная цена не может быть больше максимальной");
        return;
    }

    updateUrl();
    loadCatalog();
});


document.getElementById("reset-filters")
    .addEventListener("click", resetFilters);


sortSelect.addEventListener("change", function () {
    updateUrl();
    renderCatalog();
});


loadFilters();
loadCatalog();