// All localized URLs are public and explicit. English keeps the original URLs.
export const languages = {
  en: {name:"English", prefix:"", og:"en_US"},
  ru: {name:"Русский", prefix:"/ru", og:"ru_RU"},
  "zh-Hans": {name:"简体中文", prefix:"/zh-hans", og:"zh_CN"},
  hi: {name:"हिन्दी", prefix:"/hi", og:"hi_IN"}
};
export const locales = Object.keys(languages);
export const translations = locales.filter(key => key !== "en");
export const entryURL = (lang, agents = false) => languages[lang].prefix + (agents ? "/agents" : "/");
