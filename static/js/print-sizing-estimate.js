(() => {
    "use strict";
    const button = document.getElementById("print-sizing-estimate");
    if (!button) return;
    button.addEventListener("click", () => window.print());
    button.hidden = false;
})();
