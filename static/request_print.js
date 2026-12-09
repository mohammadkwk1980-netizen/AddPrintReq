/* Buttons added without overwriting the existing New Request / Detail templates. */
(() => {
  "use strict";
  function appendToNewRequest() {
    const requestDate = document.getElementById("req_date");
    const form = requestDate?.closest("form");
    if (!form || form.querySelector('[name="save_and_print"]')) return;

    const existingSave = form.querySelector(
      'button[type="submit"], input[type="submit"], button:not([type])'
    );
    const button = document.createElement("button");
    button.type = "submit";
    button.name = "save_and_print";
    button.value = "1";
    button.textContent = "Save & Print Request PDF";
    button.title = "Save this request first, then open the completed PDF form";
    button.className = existingSave?.className || "btn btn-primary";
    button.style.margin = "8px";
    if (existingSave) existingSave.insertAdjacentElement("afterend", button);
    else form.appendChild(button);
  }

  function appendToSavedRequest() {
    const path = location.pathname.match(/^\/requests\/(\d+)\/?$/);
    if (!path || document.getElementById("print-request-form-link")) return;
    const link = document.createElement("a");
    link.id = "print-request-form-link";
    link.href = `/requests/${path[1]}/print-form`;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "Print Request PDF";
    link.title = "Open the completed request form for printing";
    link.style.cssText = "display:inline-block;margin:8px;padding:9px 14px;" +
      "border:1px solid #126099;border-radius:7px;background:#126099;" +
      "color:#fff;text-decoration:none;font-weight:600;";
    const prior = document.querySelector('a[href$="/pdf"]');
    if (prior) prior.insertAdjacentElement("afterend", link);
    else {
      const container = document.querySelector("main") || document.body;
      container.insertBefore(link, container.firstChild);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    appendToNewRequest();
    appendToSavedRequest();
  });
})();