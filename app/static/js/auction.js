// Auction page: live high bid by polling, and a countdown on the server's clock
// (docs/04 sections 7.4 and 7.5). The server renders every value, so the page
// works without JavaScript; this keeps it current.
(function () {
  "use strict";

  var panel = document.getElementById("bid-panel");
  if (!panel) return;
  var POLL_MS = 5000;
  var statusUrl = panel.getAttribute("data-status-url");
  var status = panel.getAttribute("data-status");
  var standing = panel.getAttribute("data-standing") || null;
  var high = panel.getAttribute("data-high") || null;
  var offset = 0; // server clock minus this device's clock, in ms
  var live = document.getElementById("live-status");
  var standingBox = document.getElementById("standing");
  var input = document.getElementById("BidAmount");
  var form = document.getElementById("bid-form");
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function all(name) { return Array.prototype.slice.call(document.querySelectorAll('[data-live="' + name + '"]')); }
  function setText(name, text) { all(name).forEach(function (el) { el.textContent = text; }); }

  // ---- Countdown -------------------------------------------------------------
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

  var clock = panel.querySelector("[data-countdown][data-close-utc]");
  var clockText = clock && clock.querySelector("[data-countdown-text]");
  var closeAt = clock ? Date.parse(clock.getAttribute("data-close-utc")) : NaN;
  // Until the first poll gives the server time, trust the server-rendered seconds.
  if (clock) offset = (closeAt - Date.now()) - parseInt(clock.getAttribute("data-seconds-left"), 10) * 1000;

  function setTone(el, tone) {
    ["text-muted", "text-warning", "text-danger"].forEach(function (c) { el.classList.toggle(c, c === tone); });
  }

  function tick() {
    if (!clock || isNaN(closeAt)) return;
    var left = Math.max(0, Math.floor((closeAt - (Date.now() + offset)) / 1000));
    clockText.textContent = timeLeft(left);
    // Steel above 1 hour, amber under 1 hour, red under 5 minutes; the time is
    // always text too, so colour is never the only signal.
    setTone(clock, left < 300 ? "text-danger" : left < 3600 ? "text-warning" : "text-muted");
    if (left === 0 && form) {
      var button = form.querySelector("button[type='submit']");
      if (button && !button.disabled) {
        button.disabled = true;
        button.textContent = "Bidding closed";
      }
    }
  }

  // ---- Live changes ------------------------------------------------------------
  function announce(text) {
    if (!live) return;
    live.textContent = "";
    // A fresh text node after clearing makes screen readers announce it once.
    window.setTimeout(function () { live.textContent = text; }, 50);
  }

  function flashPrice() {
    if (reduceMotion) return; // the new figure is already there; no animation
    all("price").forEach(function (el) {
      el.classList.remove("flash-once");
      void el.offsetWidth; // restart the animation
      el.classList.add("flash-once");
    });
  }

  function badge(cls, label) {
    var p = document.createElement("p");
    p.className = "mb-4";
    var span = document.createElement("span");
    span.className = cls + (reduceMotion ? "" : " badge-settle");
    span.textContent = label;
    p.appendChild(span);
    return p;
  }

  function showStanding(next) {
    if (!standingBox) return;
    standingBox.textContent = "";
    if (next === "Leading") standingBox.appendChild(badge("badge-solid-success", "You’re the high bidder"));
    else if (next === "Outbid") standingBox.appendChild(badge("badge-solid-danger", "You’ve been outbid"));
    panel.classList.toggle("bid-panel-outbid", next === "Outbid"); // the edge changes at once
  }

  function apply(data) {
    offset = Date.parse(data.server_now_utc) - Date.now();
    closeAt = Date.parse(data.close_utc);

    // The auction opened, closed or was withdrawn: show the server's page for it.
    if (data.status !== status) {
      window.location.reload();
      return;
    }

    var priceChanged = data.current_high_bid !== high;
    if (priceChanged) {
      high = data.current_high_bid;
      setText("price", data.current_high_bid_display);
      setText("price-bar", data.current_high_bid_display);
      setText("price-label", data.has_bids ? "Current bid" : "Starting bid");
      setText("bid-count", data.bid_count === 0 ? "No bids yet" : data.bid_count + (data.bid_count === 1 ? " bid" : " bids"));
      setText("min-next", data.min_next_bid_display);
      flashPrice();
      if (input) {
        input.setAttribute("data-min", data.min_next_bid);
        // Refill the amount with the new minimum unless the bidder is typing in it.
        if (document.activeElement !== input) input.value = data.min_next_bid;
      }
    }

    var next = data.viewer_standing;
    if (next !== standing) {
      showStanding(next);
      if (next === "Outbid") {
        announce("You’ve been outbid. New high bid " + data.current_high_bid_display + ".");
      } else if (next === "Leading") {
        announce("You’re the high bidder at " + data.current_high_bid_display + ".");
      } else if (priceChanged) {
        announce("New high bid " + data.current_high_bid_display + ".");
      }
      standing = next;
    } else if (priceChanged) {
      announce("New high bid " + data.current_high_bid_display + ".");
    }
  }

  // ---- Polling -------------------------------------------------------------------
  var timer = null;
  var busy = false;

  function poll() {
    if (busy || document.hidden) return;
    busy = true;
    fetch(statusUrl, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) { if (data) apply(data); })
      .catch(function () { /* offline for a moment: the next poll tries again */ })
      .then(function () { busy = false; });
  }

  function start() {
    if (!timer) timer = window.setInterval(poll, POLL_MS);
  }
  function stop() {
    if (timer) { window.clearInterval(timer); timer = null; }
  }

  // Pause while the tab is hidden; check at once when it comes back.
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) stop();
    else { poll(); start(); }
  });

  // Only live and upcoming auctions change; a closed one is final.
  if (status === "Active" || status === "Scheduled") {
    start();
    poll();
  }
  tick();
  window.setInterval(tick, 1000);
})();
