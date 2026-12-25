// Shared by the report page and the list page. LOCALES and DEFAULT_LANG are defined just above this.
// The language comes from the link (#lang=..), then the last choice kept by the browser, then the default.
const LANG_KEY = 'aoe2-recap-lang';
let LANG = (() => {
  const fromLink = new URLSearchParams(location.hash.slice(1)).get('lang');
  let kept = null; try { kept = localStorage.getItem(LANG_KEY); } catch (e) {}
  return [fromLink, kept, DEFAULT_LANG].find(c => c && LOCALES[c]) || 'en';
})();
const T = (key, vars) => {
  let s = LOCALES[LANG][key] ?? LOCALES.en[key] ?? key;
  for (const k in vars || {}) s = s.replaceAll('{' + k + '}', vars[k]);
  return s;
};
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
// Fill the language menu and call render() now and on every change.
function langMenu(select, render) {
  select.innerHTML = Object.keys(LOCALES).map(c => `<option value="${c}">${esc(LOCALES[c]._name || c)}</option>`).join('');
  const apply = () => {
    document.documentElement.lang = LANG; select.value = LANG;
    for (const el of document.querySelectorAll('[data-i18n]')) el.textContent = T(el.dataset.i18n);
    render();
  };
  select.onchange = () => {
    LANG = select.value; try { localStorage.setItem(LANG_KEY, LANG); } catch (e) {}
    history.replaceState(null, '', '#lang=' + LANG); apply();
  };
  apply();
}
