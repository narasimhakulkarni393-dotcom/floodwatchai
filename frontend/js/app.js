// App bootstrap
document.addEventListener('DOMContentLoaded', async () => {
  if (typeof I18n !== 'undefined') {
    await I18n.init();
  }
  const monsoonBanner = document.getElementById('monsoon-banner');
  if (monsoonBanner) {
    const m = new Date().getMonth() + 1;
    const active = m >= 6 && m <= 11;
    monsoonBanner.setAttribute('data-i18n', active ? 'monsoon_active' : 'monsoon_off');
    if (I18n.dict[active ? 'monsoon_active' : 'monsoon_off']) {
      monsoonBanner.textContent = I18n.dict[active ? 'monsoon_active' : 'monsoon_off'];
    }
  }
  if (document.getElementById('map')) {
    initKarnatakaMap('map');
  }
});
