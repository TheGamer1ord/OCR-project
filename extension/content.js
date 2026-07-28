(function () {
  let toastEl = null;
  let toastTimer = null;

  function ensureToast() {
    if (toastEl) return toastEl;
    toastEl = document.createElement("div");
    toastEl.id = "jp-en-ocr-toast";
    Object.assign(toastEl.style, {
      position: "fixed",
      zIndex: "2147483647",
      left: "50%",
      bottom: "24px",
      transform: "translateX(-50%)",
      maxWidth: "min(90vw, 420px)",
      padding: "10px 16px",
      borderRadius: "10px",
      background: "rgba(20, 24, 32, 0.92)",
      color: "#f5f7fa",
      font: "13px/1.4 Segoe UI, system-ui, sans-serif",
      boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
      pointerEvents: "none",
      opacity: "0",
      transition: "opacity 0.2s ease",
    });
    document.documentElement.appendChild(toastEl);
    return toastEl;
  }

  function showStatus(message, isError) {
    const el = ensureToast();
    el.textContent = message;
    el.style.background = isError
      ? "rgba(140, 30, 30, 0.94)"
      : "rgba(20, 24, 32, 0.92)";
    el.style.opacity = "1";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.style.opacity = "0";
    }, isError ? 6000 : 3500);
  }

  function findImage(srcUrl) {
    return (
      [...document.images].find(
        (img) => img.currentSrc === srcUrl || img.src === srcUrl
      ) || null
    );
  }

  function applyOverlay(srcUrl, resultDataUrl) {
    const img = findImage(srcUrl);
    if (!img) {
      showStatus("Could not find the image to update.", true);
      return;
    }

    const previous = img.getAttribute("data-jp-en-original") || img.src;
    img.setAttribute("data-jp-en-original", previous);
    img.src = resultDataUrl;
    img.srcset = "";
    showStatus("Done — English overlay applied on the image.");
  }

  chrome.runtime.onMessage.addListener((message) => {
    if (message?.type === "SHOW_STATUS") {
      showStatus(message.message || "", !!message.error);
    }
    if (message?.type === "APPLY_OVERLAY") {
      applyOverlay(message.srcUrl, message.resultDataUrl);
    }
  });
})();
