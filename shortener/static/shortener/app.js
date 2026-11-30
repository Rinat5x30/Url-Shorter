// Кнопка «Копировать»: кладёт короткую ссылку в буфер обмена.
// Кнопка есть только после создания ссылки, поэтому сначала проверяем, что она на странице.
const copyButton = document.getElementById("copy-button");
const copyStatus = document.getElementById("copy-status");

if (copyButton) {
    copyButton.addEventListener("click", async () => {
        const shortUrl = copyButton.dataset.url;
        try {
            // Clipboard API работает только на HTTPS и localhost.
            await navigator.clipboard.writeText(shortUrl);
            copyStatus.textContent = "Ссылка скопирована.";
        } catch (error) {
            // Запасной вариант: показываем ссылку целиком, чтобы её скопировали вручную.
            copyStatus.textContent = "Скопируйте вручную: " + shortUrl;
        }
    });
}

// Код в строке ссылки — поле ввода. Подгоняем его ширину под длину кода,
// чтобы «/» стоял сразу после кода (шрифт моноширинный, 1ch — ширина одного символа).
const codeInput = document.getElementById("code-input");

function fitWidth() {
    // Символы кода + внутренние отступы (2 × 0.125rem) + рамка (2 × 2px), как в style.css.
    const chars = Math.max(codeInput.value.length, 1);
    codeInput.style.width = `calc(${chars}ch + 0.25rem + 4px)`;
}

if (codeInput) {
    codeInput.addEventListener("input", fitWidth);
    fitWidth();
}

// «Изменить»: код прямо в строке ссылки становится редактируемым — без перезагрузки страницы.
// Без JavaScript «Изменить» и «Отмена» — обычные ссылки, и режим переключает сервер.
const codeForm = document.getElementById("code-form");

if (codeForm) {
    const viewActions = document.getElementById("view-actions");
    const editActions = document.getElementById("edit-actions");

    function setEditing(editing) {
        codeInput.readOnly = !editing;
        viewActions.hidden = editing;
        editActions.hidden = !editing;
        copyStatus.classList.remove("result__status--error");
        copyStatus.textContent = editing ? copyStatus.dataset.help : "";
        if (editing) {
            codeInput.focus();
            codeInput.select();
        } else {
            codeInput.value = codeInput.dataset.code; // «Отмена» возвращает исходный код
            fitWidth();
            document.getElementById("edit-link").focus(); // фокус возвращается на «Изменить»
        }
    }

    document.getElementById("edit-link").addEventListener("click", (event) => {
        event.preventDefault(); // не переходим по ссылке ?edit=1 — переключаем на месте
        setEditing(true);
    });
    document.getElementById("cancel-link").addEventListener("click", (event) => {
        event.preventDefault();
        setEditing(false);
    });
}

// Кнопка «Получить QR-код»: подставляет адрес картинки (сервер рисует её только сейчас)
// и показывает блок с QR-кодом и ссылкой на скачивание.
const qrButton = document.getElementById("qr-button");

if (qrButton) {
    const qrBox = document.getElementById("qr-box");
    const qrImage = document.getElementById("qr-image");

    qrButton.addEventListener("click", () => {
        qrImage.src = qrImage.dataset.src;
        qrBox.hidden = false;
        qrButton.hidden = true;
    });
}
