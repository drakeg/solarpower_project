(() => {
    "use strict";
    const rows = document.getElementById("worksheet-input-rows");
    const template = document.getElementById("worksheet-empty-row");
    const button = document.getElementById("worksheet-add-row");
    const status = document.getElementById("worksheet-row-status");
    const total = document.getElementById("id_form-TOTAL_FORMS");
    const maximum = document.getElementById("id_form-MAX_NUM_FORMS");
    if (!rows || !template || !button || !status || !total || !maximum) return;
    const limit = Number(maximum.value);
    if (!Number.isInteger(limit) || limit < 1) return;
    function refresh() {
        const count = Number(total.value);
        button.disabled = !Number.isInteger(count) || count < 0 || count >= limit;
        status.textContent = count + " of " + limit + " appliance rows available" +
            (count >= limit ? " (limit reached)." : ".");
    }
    button.hidden = false;
    refresh();
    button.addEventListener("click", () => {
        const index = Number(total.value);
        if (!Number.isInteger(index) || index < 0 || index >= limit) return;
        const fragment = template.content.cloneNode(true);
        fragment.querySelectorAll("*").forEach(element => {
            for (const attribute of Array.from(element.attributes)) {
                if (attribute.value.includes("__prefix__")) {
                    element.setAttribute(attribute.name, attribute.value.replaceAll("__prefix__", String(index)));
                }
            }
        });
        fragment.querySelectorAll("label").forEach(label => {
            label.textContent = label.textContent.replaceAll("__row_number__", String(index + 1));
        });
        const firstInput = fragment.querySelector("input");
        rows.appendChild(fragment);
        total.value = String(index + 1);
        refresh();
        if (firstInput) firstInput.focus();
    });
})();
