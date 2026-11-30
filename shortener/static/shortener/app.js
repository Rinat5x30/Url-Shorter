const copyButton = document.getElementById("copy-button");
const copyStatus = document.getElementById("copy-status");

if (copyButton) {
    copyButton.addEventListener("click", async () => {
        const shortUrl = copyButton.dataset.url;
        try {
            await navigator.clipboard.writeText(shortUrl);
            copyStatus.textContent = "Ссылка скопирована.";
        } catch (error) {
            copyStatus.textContent = "Скопируйте вручную: " + shortUrl;
        }
    });
}

const codeInput = document.getElementById("code-input");

function fitWidth() {
    const chars = Math.max(codeInput.value.length, 1);
    codeInput.style.width = `calc(${chars}ch + 0.25rem + 4px)`;
}

if (codeInput) {
    codeInput.addEventListener("input", fitWidth);
    fitWidth();
}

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
            codeInput.value = codeInput.dataset.code;
            fitWidth();
            document.getElementById("edit-link").focus();
        }
    }

    document.getElementById("edit-link").addEventListener("click", (event) => {
        event.preventDefault();
        setEditing(true);
    });
    document.getElementById("cancel-link").addEventListener("click", (event) => {
        event.preventDefault();
        setEditing(false);
    });
}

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
