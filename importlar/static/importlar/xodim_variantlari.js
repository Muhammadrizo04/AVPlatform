// Excel import ko'rib chiqish sahifasi: xodimlar ro'yxati sahifada bir marta (<template id="xodim-variantlari">);
// har javobgar ro'yxati (select[data-xodim-variantlari]) serverdan faqat «— bo'sh —» va tanlangan variant bilan
// keladi (JS'siz ham joriy qiymat yuboriladi). Bu yerda to'liq ro'yxat qo'shiladi, tanlangan qiymat saqlanadi.
(function () {
  function toldir() {
    var shablon = document.getElementById("xodim-variantlari");
    if (!shablon) return;
    document.querySelectorAll("select[data-xodim-variantlari]").forEach(function (s) {
      var qiymat = s.value;
      while (s.options.length > 1) s.remove(1);  // «— bo'sh —» qoladi
      s.appendChild(shablon.content.cloneNode(true));
      s.value = qiymat;
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", toldir);
  else toldir();
})();
