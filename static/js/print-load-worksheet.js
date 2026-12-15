(() => {
    "use strict";
    const button = document.getElementById("print-load-worksheet");
    if (!button) return;
    button.addEventListener("click", () => window.print());
    button.hidden = false;
})();
