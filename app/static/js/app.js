// Small behaviors shared by every page. Pages work without JavaScript;
// this only adds conveniences.
(function () {
  "use strict";

  // Dismiss buttons on alerts (design-system.md section 5: errors stay until dismissed).
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-dismiss-alert]");
    if (button) {
      var alertBox = button.closest("[role='alert'], [role='status']");
      if (alertBox) alertBox.remove();
    }
  });

  // Move focus to a form's error summary so keyboard and screen reader
  // users land on the list of problems.
  var summary = document.getElementById("error-summary");
  if (summary) summary.focus();

  // Show/hide password toggles (ui-ux-pro-max: password visibility). The
  // button ships hidden and only appears when this script runs.
  document.querySelectorAll("[data-password-toggle]").forEach(function (button) {
    var input = document.getElementById(button.getAttribute("data-password-toggle"));
    if (!input) return;
    button.hidden = false;
    var label = button.firstChild;
    button.addEventListener("click", function () {
      var showing = input.type === "text";
      input.type = showing ? "password" : "text";
      button.setAttribute("aria-pressed", String(!showing));
      label.nodeValue = showing ? "Show" : "Hide";
    });
  });
  // Never submit a password in a visible field state left over from the toggle.
  document.addEventListener("submit", function (event) {
    event.target.querySelectorAll("[data-password-toggle]").forEach(function (button) {
      var input = document.getElementById(button.getAttribute("data-password-toggle"));
      if (input) input.type = "password";
    });
  });

  // Disclosure panels (the auction filters) start open on wide screens, where
  // there is room beside the results; on phones they stay a tap away.
  if (window.matchMedia && window.matchMedia("(min-width: 1024px)").matches) {
    document.querySelectorAll("details[data-open-wide]").forEach(function (d) { d.open = true; });
  }

  // Bid amount: once a rejected amount is corrected to a valid one (money
  // format, at least the minimum next bid), clear the error at once
  // (ui-ux-pro-max: clear errors after correction). The server still decides.
  var bidInput = document.getElementById("BidAmount");
  if (bidInput && bidInput.getAttribute("aria-invalid") === "true") {
    bidInput.addEventListener("input", function () {
      var text = bidInput.value.replace(/[$,\s]/g, "");
      var min = parseFloat(bidInput.getAttribute("data-min"));
      if (/^\d+(\.\d{1,2})?$/.test(text) && parseFloat(text) >= min) {
        bidInput.removeAttribute("aria-invalid");
        bidInput.classList.remove("input-error");
        var error = document.getElementById("BidAmount-error");
        if (error) error.hidden = true;
      }
    });
  }

  // Staff bid history: while the auction is live, reload when a new bid
  // arrives or the auction closes (checked every 5 s, paused in a hidden tab).
  var refresh = document.getElementById("refresh-note");
  if (refresh && window.fetch) {
    var url = refresh.getAttribute("data-refresh-url");
    var count = refresh.getAttribute("data-bid-count");
    var state = refresh.getAttribute("data-status");
    window.setInterval(function () {
      if (document.hidden) return;
      fetch(url, { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (d && (String(d.bid_count) !== count || d.status !== state)) window.location.reload();
        })
        .catch(function () {});
    }, 5000);
  }

  // Print buttons on reports: shown only when this script can work them.
  document.querySelectorAll("[data-print]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () { window.print(); });
  });

  // Forms that change something for good ask first (second chance offer).
  // Without JavaScript the form still posts; the server checks every rule.
  document.addEventListener("submit", function (event) {
    var question = event.target.getAttribute("data-confirm");
    if (question && !window.confirm(question)) event.preventDefault();
  }, true);

  // Stop double submits: disable the submit button and show its busy label.
  document.addEventListener("submit", function (event) {
    if (event.defaultPrevented) return;
    var form = event.target;
    var button = form.querySelector("button[type='submit'][data-busy-label]");
    if (button) {
      if (button.disabled) { event.preventDefault(); return; }
      button.disabled = true;
      button.textContent = button.getAttribute("data-busy-label");
    }
  });
})();
