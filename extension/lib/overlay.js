/**
 * Draw English translations over Japanese OCR bounding boxes.
 */

function sampleBackground(ctx, x, y, w, h) {
  const sx = Math.max(0, Math.floor(x));
  const sy = Math.max(0, Math.floor(y));
  const sw = Math.max(1, Math.floor(w));
  const sh = Math.max(1, Math.floor(h));
  try {
    const { data } = ctx.getImageData(sx, sy, Math.min(sw, 8), Math.min(sh, 8));
    let r = 0,
      g = 0,
      b = 0,
      n = 0;
    for (let i = 0; i < data.length; i += 4) {
      r += data[i];
      g += data[i + 1];
      b += data[i + 2];
      n++;
    }
    if (!n) return "rgb(255,255,255)";
    return `rgb(${Math.round(r / n)},${Math.round(g / n)},${Math.round(b / n)})`;
  } catch {
    return "rgb(255,255,255)";
  }
}

function luminanceFromFill(fill) {
  const m = fill.match(/\d+/g);
  if (!m || m.length < 3) return 255;
  const [r, g, b] = m.map(Number);
  return 0.299 * r + 0.587 * g + 0.114 * b;
}

function fitFontSize(ctx, text, maxW, maxH) {
  let low = 8;
  let high = Math.max(10, Math.floor(maxH * 0.9));
  let best = low;
  while (low <= high) {
    const mid = (low + high) >> 1;
    ctx.font = `bold ${mid}px "Segoe UI", Arial, sans-serif`;
    const width = ctx.measureText(text).width;
    const height = mid * 1.2;
    if (width <= maxW && height <= maxH) {
      best = mid;
      low = mid + 1;
    } else {
      high = mid - 1;
    }
  }
  return best;
}

function wrapText(ctx, text, maxW) {
  const words = text.split(/\s+/).filter(Boolean);
  if (!words.length) return [text];
  const lines = [];
  let line = words[0];
  for (let i = 1; i < words.length; i++) {
    const test = `${line} ${words[i]}`;
    if (ctx.measureText(test).width <= maxW) {
      line = test;
    } else {
      lines.push(line);
      line = words[i];
    }
  }
  lines.push(line);
  return lines;
}

/**
 * @param {HTMLImageElement|HTMLCanvasElement|ImageBitmap} source
 * @param {Array<{bbox:{x0:number,y0:number,x1:number,y1:number}, text:string, translation:string}>} regions
 * @returns {string} PNG data URL
 */
export function renderOverlay(source, regions) {
  const canvas = document.createElement("canvas");
  const w = source.naturalWidth || source.width;
  const h = source.naturalHeight || source.height;
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(source, 0, 0);

  for (const region of regions) {
    const { x0, y0, x1, y1 } = region.bbox;
    const pad = 2;
    const x = Math.max(0, x0 - pad);
    const y = Math.max(0, y0 - pad);
    const boxW = Math.min(w - x, x1 - x0 + pad * 2);
    const boxH = Math.min(h - y, y1 - y0 + pad * 2);
    if (boxW < 4 || boxH < 4) continue;

    const fill = sampleBackground(ctx, x, y, boxW, boxH);
    ctx.fillStyle = fill;
    ctx.globalAlpha = 0.92;
    ctx.fillRect(x, y, boxW, boxH);
    ctx.globalAlpha = 1;

    const text = region.translation || region.text || "";
    if (!text) continue;

    const fontSize = fitFontSize(ctx, text, boxW - 4, boxH - 4);
    ctx.font = `bold ${fontSize}px "Segoe UI", Arial, sans-serif`;
    ctx.fillStyle = luminanceFromFill(fill) > 128 ? "#141414" : "#f0f0f0";
    ctx.textBaseline = "top";

    const lines = wrapText(ctx, text, boxW - 4);
    const lineH = fontSize * 1.15;
    const totalH = lines.length * lineH;
    let ty = y + Math.max(0, (boxH - totalH) / 2);

    for (const line of lines) {
      const tw = ctx.measureText(line).width;
      const tx = x + Math.max(0, (boxW - tw) / 2);
      ctx.fillText(line, tx, ty);
      ty += lineH;
    }
  }

  return canvas.toDataURL("image/png");
}
