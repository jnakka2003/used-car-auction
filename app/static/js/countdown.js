// Countdowns on the homepage, auction list and auction page. The server renders each one (data-seconds-left is
// measured on the server clock), so this only keeps them ticking. Without
// JavaScript the page still shows the time left as of page load.
(function () {
  "use strict";

  // Same format as time_left() in app/templating.py.
  function timeLeft(seconds) {
    if (seconds <= 0) return "Bidding closed";
    var days = Math.floor(seconds / 86400);
    var hours = Math.floor((seconds % 86400) / 3600);
    var minutes = Math.floor((seconds % 3600) / 60);
    var secs = seconds % 60;
    if (days) return days + "d " + hours + "h";
    if (hours) return hours + "h " + minutes + "m";
    return minutes + "m " + (secs < 10 ? "0" : "") + secs + "s";
  }

  var loadedAt = Date.now();
  var timers = Array.prototype.map.call(
    document.querySelectorAll("[data-countdown]"),
    function (el) {
      return {
        el: el,
        text: el.querySelector("[data-countdown-text]"),
        seconds: parseInt(el.getAttribute("data-seconds-left"), 10),
      };
    }
  );
  if (!timers.length) return;

  function tick() {
    var elapsed = Math.floor((Date.now() - loadedAt) / 1000);
    timers.forEach(function (t) {
      var left = Math.max(0, t.seconds - elapsed);
      t.text.textContent = timeLeft(left);
      // Amber under 1 hour, red under 5 minutes (docs/04 section 7.5); the
      // time is always text too, so colour is never the only signal.
      if (left < 300) {
        t.el.classList.remove("text-muted", "text-warning");
        t.el.classList.add("text-danger");
      } else if (left < 3600) {
        t.el.classList.remove("text-muted");
        t.el.classList.add("text-warning");
      }
    });
  }

  setInterval(tick, 1000);
})();
