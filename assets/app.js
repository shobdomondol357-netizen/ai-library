(function () {
  var q = document.getElementById("q");
  var list = document.getElementById("list");
  var count = document.getElementById("count");
  if (!q || !list) return;

  var cards = Array.prototype.slice.call(list.querySelectorAll(".card"));

  function update() {
    var term = q.value.trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var hay = card.getAttribute("data-search") || "";
      var ok = !term || hay.indexOf(term) !== -1;
      card.style.display = ok ? "" : "none";
      if (ok) shown++;
    });
    if (count) {
      count.textContent = term ? shown + " / " + cards.length : cards.length + " নথি";
    }
    var empty = list.querySelector(".empty");
    if (empty) empty.style.display = term && shown === 0 ? "" : "none";
  }

  q.addEventListener("input", update);
  update();
})();

function copyPrompt() {
  var el = document.getElementById("prompt");
  if (!el) return;
  var text = el.textContent;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(function () {
      flash("কপি হয়েছে ✓");
    }, function () { fallback(text); });
  } else {
    fallback(text);
  }
}

function fallback(text) {
  var ta = document.createElement("textarea");
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand("copy"); flash("কপি হয়েছে ✓"); } catch (e) { flash("কপি করা যায়নি"); }
  document.body.removeChild(ta);
}

function flash(msg) {
  var el = document.createElement("div");
  el.textContent = msg;
  el.style.cssText =
    "position:fixed;left:50%;bottom:28px;transform:translateX(-50%);" +
    "background:#0f766e;color:#fff;padding:10px 18px;border-radius:999px;" +
    "font:14px system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.25);z-index:99";
  document.body.appendChild(el);
  setTimeout(function () { el.remove(); }, 1600);
}
