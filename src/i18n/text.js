import en from "./en.json" with {type:"json"};
import ru from "./ru.json" with {type:"json"};
import zh from "./zh-Hans.json" with {type:"json"};
import hi from "./hi.json" with {type:"json"};

export const translationsByLanguage = { en, ru, "zh-Hans": zh, hi };

// Commands, link targets, code fragments and data examples remain owned by
// the English guide. Reject incomplete translations and markup drift at build.
const blockNames = ["headline","intro","resources","claude","claudeSetup","skill","example",
  "lookup","browser","directory","bulk","connect","transport","library","local","command",
  "planning","plan","progress","review","checks"];
function locked(text) {
  return (text.match(/<code>[^<]*<\/code>|<[^>]+>|https?:\/\/[^\s<"]+/g) ?? []).map(value => value.replace(/\.$/,"")).sort().join("\n");
}
export function translateGuide(english, locale) {
  const text = translationsByLanguage[locale].agents;
  let offset = 0;
  const blocks = english.main.replace(/<(h1|h2|p|pre)>([\s\S]*?)<\/\1>/g, (markup, tag, source) => {
    if (tag === "pre" && !source.startsWith("Read ")) return markup;
    const key = blockNames[offset++];
    if (!text.blocks[key] || locked(text.blocks[key]) !== locked(source))
      throw Error("Check protected markup in "+locale+" · "+key);
    return "<"+tag+">"+text.blocks[key]+"</"+tag+">";
  });
  if (offset !== blockNames.length) throw Error("The English setup guide changed. Review translations.");
  return {main:blocks,title:text.title,desc:text.description};
}
