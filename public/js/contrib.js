/* Contribution heatmap: hovering or tapping a tile names the day and its count.
   Optional layer: the SVG is static and reads fine without this file. */
(function () {
  "use strict";
  var svg = document.querySelector(".contrib-svg");
  if (!svg || !svg.dataset.counts) return;
  var wrap = svg.closest(".contrib");
  var counts = svg.dataset.counts.split(",");
  var parts = svg.dataset.first.split("-");
  var start = Date.UTC(+parts[0], +parts[1] - 1, +parts[2]);
  var startRow = new Date(start).getUTCDay();
  var LEFT = 30, TOP = 22, PITCH = 13;
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var hot = null;

  var tip = document.createElement("div");
  tip.className = "contrib-tip";
  wrap.appendChild(tip);

  function describe(el) {
    var col = Math.round((parseFloat(el.getAttribute("x")) - LEFT) / PITCH);
    var row = Math.round((parseFloat(el.getAttribute("y")) - TOP) / PITCH);
    var i = col * 7 + row - startRow;
    if (i < 0 || i >= counts.length) return null;
    var d = new Date(start + i * 86400000);
    var n = +counts[i];
    var day = d.getUTCDate() + " " + MONTHS[d.getUTCMonth()] + " " + d.getUTCFullYear();
    if (n === 0) return "No contributions on " + day;
    return n + (n === 1 ? " contribution on " : " contributions on ") + day;
  }

  function paint(el, clientX, clientY) {
    var text = describe(el);
    if (!text) return;
    if (hot !== el) {
      if (hot) hot.classList.remove("hot");
      hot = el;
      el.classList.add("hot");
    }
    tip.textContent = text;
    tip.hidden = false;
    var box = wrap.getBoundingClientRect();
    var half = tip.offsetWidth / 2;
    var x = clientX - box.left;
    x = Math.max(half + 4, Math.min(box.width - half - 4, x));
    tip.style.left = x + "px";
    tip.style.top = Math.max(tip.offsetHeight + 8, clientY - box.top - 12) + "px";
  }

  function clear() {
    if (hot) { hot.classList.remove("hot"); hot = null; }
    tip.hidden = true;
  }

  function tile(ev) {
    var el = ev.target;
    return el && el.tagName && el.tagName.toLowerCase() === "use" ? el : null;
  }

  svg.addEventListener("pointermove", function (ev) {
    var el = tile(ev);
    if (el) paint(el, ev.clientX, ev.clientY); else clear();
  });
  svg.addEventListener("pointerdown", function (ev) {
    var el = tile(ev);
    if (el) paint(el, ev.clientX, ev.clientY);
  });
  svg.addEventListener("pointerleave", clear);
  window.addEventListener("scroll", clear, { passive: true });
})();
