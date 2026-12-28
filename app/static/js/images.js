// Product pictures: draws emojis as images and removes the background of photos

function newCanvas(width, height) {
    return Object.assign(document.createElement('canvas'), { width, height });
}

// Cuts away transparent borders, so that everything stands on the shelf
function trim(canvas) {
    const { width: w, height: h } = canvas;
    const pixels = canvas.getContext('2d').getImageData(0, 0, w, h).data;
    let left = w, right = 0, top = h, bottom = 0;
    for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
            if (pixels[(y * w + x) * 4 + 3] > 24) {
                left = Math.min(left, x); right = Math.max(right, x);
                top = Math.min(top, y); bottom = Math.max(bottom, y);
            }
        }
    }
    const result = newCanvas(Math.max(1, right - left + 1), Math.max(1, bottom - top + 1));
    result.getContext('2d').drawImage(canvas, -left, -top);
    return result;
}

const emojiImages = new Map();
function emojiImage(emoji) {
    if (!emojiImages.has(emoji)) {
        const canvas = newCanvas(320, 320);
        const ctx = canvas.getContext('2d');
        ctx.font = '220px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(emoji, 160, 160);
        emojiImages.set(emoji, trim(canvas).toDataURL('image/png'));
    }
    return emojiImages.get(emoji);
}

// Photo if there is one (and it loads), otherwise the emoji
function pictureOf(item, fallback = '🛒') {
    const emoji = () => emojiImage(item.emoji || fallback);
    const img = el('img', { alt: '', draggable: false });
    if (item.image_url) img.onerror = () => { img.onerror = null; img.src = emoji(); };
    img.src = item.image_url || emoji();
    return img;
}

// Flood fill from the photo's border inwards. Returns { canvas, rest }:
// rest is the share of the photo that is left, null if it already had a transparent background.
// shortcut: needs a calm, plain background; use a segmentation model if photos on busy backgrounds matter
function cutOut(image, strength) {
    const scale = Math.min(1, 800 / Math.max(image.width, image.height));
    const w = Math.round(image.width * scale), h = Math.round(image.height * scale), n = w * h;
    const canvas = newCanvas(w, h);
    const ctx = canvas.getContext('2d');
    ctx.drawImage(image, 0, 0, w, h);
    const data = ctx.getImageData(0, 0, w, h);
    const p = data.data;
    let transparent = 0;
    for (let i = 0; i < n; i++) if (p[i * 4 + 3] < 128) transparent++;
    if (transparent > n / 100) return { canvas: trim(canvas), rest: null };

    const colorAt = (i) => [p[i * 4], p[i * 4 + 1], p[i * 4 + 2]];
    // Between neighbours: brightness counts less than color, so soft shadows don't stop the fill
    const stepDistance = (i, color) => {
        const r = p[i * 4] - color[0], g = p[i * 4 + 1] - color[1], b = p[i * 4 + 2] - color[2], light = (r + g + b) / 3;
        return Math.hypot(r - light, g - light, b - light) * 1.6 + Math.abs(light) * 0.6;
    };
    // Against the background: a shadow is the same color, only darker
    const backgroundDistance = (i, color) => {
        const r = p[i * 4], g = p[i * 4 + 1], b = p[i * 4 + 2];
        const shade = Math.min(1.2, Math.max(0.45, (r + g + b) / (color[0] + color[1] + color[2] + 1)));
        return Math.hypot(r - color[0] * shade, g - color[1] * shade, b - color[2] * shade) * 1.6 + Math.abs(1 - shade) * 40;
    };
    const neighbours = (i) => {
        const x = i % w, list = [];
        if (x) list.push(i - 1);
        if (x < w - 1) list.push(i + 1);
        if (i >= w) list.push(i - w);
        if (i < n - w) list.push(i + w);
        return list;
    };

    const removed = new Uint8Array(n), origin = new Int32Array(n), stack = [];
    const spread = () => {
        while (stack.length) {
            const i = stack.pop();
            for (const j of neighbours(i)) {
                if (!removed[j] && stepDistance(j, colorAt(i)) < strength * 0.4 && backgroundDistance(j, colorAt(origin[i])) < strength) {
                    removed[j] = 1; origin[j] = origin[i]; stack.push(j);
                }
            }
        }
    };
    const border = [0, 0, 0];
    let borderCount = 0;
    for (let i = 0; i < n; i++) {
        if (i < w || i >= n - w || i % w === 0 || i % w === w - 1) {
            removed[i] = 1; origin[i] = i; stack.push(i);
            colorAt(i).forEach((value, k) => { border[k] += value; });
            borderCount++;
        }
    }
    spread();

    // Enclosed holes (pretzel). Only on colored backgrounds, else white labels and highlights would vanish
    const background = border.map((value) => value / borderCount);
    if (Math.max(...background) - Math.min(...background) > 40) {
        const seen = new Uint8Array(n);
        const isHole = (i) => !removed[i] && !seen[i] && backgroundDistance(i, background) < strength * 0.7;
        for (let i = 0; i < n; i++) {
            if (!isHole(i)) continue;
            const part = [i];
            seen[i] = 1;
            for (let k = 0; k < part.length; k++) for (const j of neighbours(part[k])) if (isHole(j)) { seen[j] = 1; part.push(j); }
            if (part.length > n * 0.002) {
                part.forEach((j) => { removed[j] = 1; origin[j] = j; stack.push(j); });
                spread();
            }
        }
    }

    // Drop crumbs: keep only parts with at least 5 % of the largest one
    const part = new Int32Array(n), sizes = [0];
    for (let i = 0; i < n; i++) {
        if (removed[i] || part[i]) continue;
        const id = sizes.push(0) - 1;
        part[i] = id;
        stack.push(i);
        while (stack.length) {
            const a = stack.pop();
            sizes[id]++;
            for (const j of neighbours(a)) if (!removed[j] && !part[j]) { part[j] = id; stack.push(j); }
        }
    }
    const largest = sizes.reduce((a, b) => Math.max(a, b), 0);
    const keep = (i) => part[i] > 0 && sizes[part[i]] >= largest * 0.05;
    let rest = 0;
    for (let i = 0; i < n; i++) {
        if (!keep(i)) { p[i * 4 + 3] = 0; continue; }
        rest++;
        const around = neighbours(i);
        p[i * 4 + 3] = 255 * around.filter(keep).length / around.length; // soft edge
    }
    ctx.putImageData(data, 0, 0);
    return { canvas: trim(canvas), rest: rest / n };
}
