// Bilingual English / Kannada (ಕನ್ನಡ) i18n loader
const I18n = {
  currentLang: localStorage.getItem('fw_lang') || 'en',
  dict: {},

  async init() {
    await this.load(this.currentLang);
    const btn = document.getElementById('lang-toggle');
    if (btn) {
      btn.addEventListener('click', () => {
        const next = this.currentLang === 'en' ? 'kn' : 'en';
        this.load(next);
      });
    }
  },

  async load(lang) {
    this.currentLang = lang;
    localStorage.setItem('fw_lang', lang);
    document.documentElement.lang = lang;
    try {
      const res = await fetch(`/i18n/${lang}.json`);
      this.dict = await res.json();
      document.querySelectorAll('[data-i18n]').forEach((el) => {
        const key = el.getAttribute('data-i18n');
        if (this.dict[key]) el.textContent = this.dict[key];
      });
      const btn = document.getElementById('lang-toggle');
      if (btn) btn.textContent = lang === 'en' ? 'ಕನ್ನಡ' : 'English';
    } catch (err) {
      console.error('Failed to load i18n:', err);
    }
  },
};
