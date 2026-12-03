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

  // Stop double submits: disable the submit button and show its busy label.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    var button = form.querySelector("button[type='submit'][data-busy-label]");
    if (button) {
      if (button.disabled) { event.preventDefault(); return; }
      button.disabled = true;
      button.textContent = button.getAttribute("data-busy-label");
    }
  });
})();
