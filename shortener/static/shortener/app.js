// Кнопка «Копировать»: кладёт короткую ссылку в буфер обмена.
// Кнопка есть только после создания ссылки, поэтому сначала проверяем, что она на странице.
const copyButton = document.getElementById("copy-button");

if (copyButton) {
    const shortUrlInput = document.getElementById("short-url");
    const copyStatus = document.getElementById("copy-status");

    copyButton.addEventListener("click", async () => {
        try {
            // Clipboard API работает только на HTTPS и localhost.
            await navigator.clipboard.writeText(shortUrlInput.value);
            copyStatus.textContent = "Ссылка скопирована.";
        } catch (error) {
            // Запасной вариант: выделяем ссылку, чтобы пользователь скопировал её сам.
            shortUrlInput.select();
            copyStatus.textContent = "Не удалось скопировать автоматически — нажмите Ctrl+C.";
        }
    });
}
