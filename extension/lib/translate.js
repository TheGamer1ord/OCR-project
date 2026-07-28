/**
 * Japanese → English translation (MyMemory free API with chunking).
 */

const MAX_CHUNK = 450;

function chunkText(text) {
  const cleaned = text.trim();
  if (cleaned.length <= MAX_CHUNK) return [cleaned];

  const parts = [];
  let current = "";
  for (const piece of cleaned.split(/(?<=[。．！？\n])/)) {
    if ((current + piece).length > MAX_CHUNK && current) {
      parts.push(current.trim());
      current = piece;
    } else {
      current += piece;
    }
  }
  if (current.trim()) parts.push(current.trim());
  return parts.length ? parts : [cleaned.slice(0, MAX_CHUNK)];
}

async function translateChunk(text) {
  const url =
    "https://api.mymemory.translated.net/get?q=" +
    encodeURIComponent(text) +
    "&langpair=ja|en";

  const res = await fetch(url);
  if (!res.ok) throw new Error(`Translation HTTP ${res.status}`);
  const data = await res.json();
  const translated = data?.responseData?.translatedText;
  if (!translated) throw new Error("Empty translation response");
  // MyMemory sometimes echoes quota warnings into the text
  if (/MYMEMORY WARNING/i.test(translated)) {
    return text;
  }
  return translated;
}

export async function translateJaToEn(text) {
  if (!text || !text.trim()) return "";
  const chunks = chunkText(text);
  const out = [];
  for (const chunk of chunks) {
    out.push(await translateChunk(chunk));
  }
  return out.join(" ").trim();
}

export async function translateMany(texts, onProgress) {
  const results = [];
  for (let i = 0; i < texts.length; i++) {
    results.push(await translateJaToEn(texts[i]));
    if (onProgress) onProgress(i + 1, texts.length);
  }
  return results;
}
