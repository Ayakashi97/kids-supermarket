const MIN_SHELF_BUTTON = 92; // 80px button + 12px gap

const socket = connect();
const stayAwake = setupKiosk('landscape');

let catalog = JSON.parse($('catalog').textContent);
let products = new Map(); // id -> product
let state = { mode: 'idle' };
let shelfId = null;
let productPage = 0;
let shelfPage = 0;
let beltOffset = 0;
const belt = new Map(); // product id -> { quantity, button }

const formatPrice = (cents) => (cents / 100).toFixed(2).replace('.', ',');
const arrowIcon = () => {
    const icon = el('span', { className: 'arrow' });
    icon.innerHTML = '<svg viewBox="0 0 24 24"><path d="M8 4l8 8-8 8"/></svg>';
    return icon;
};

// --- Shelves (categories) ---
function renderShelves() {
    const nav = $('shelves');
    const fits = Math.max(3, Math.floor((nav.clientHeight - 32 + 12) / MIN_SHELF_BUTTON));
    const all = catalog.shelves;
    const paged = all.length > fits;
    const perPage = paged ? fits - 1 : fits;
    if (shelfPage * perPage >= all.length) shelfPage = 0;

    nav.replaceChildren(...all.slice(shelfPage * perPage, (shelfPage + 1) * perPage).map((shelf) => {
        const button = el('button', { type: 'button', style: { '--c': shelf.color } }, pictureOf(shelf, '📦'));
        button.setAttribute('aria-label', shelf.name);
        button.setAttribute('aria-pressed', shelf.id === shelfId);
        press(button, () => { playSound('page'); openShelf(shelf.id); });
        return button;
    }));
    if (paged) {
        while (nav.children.length < perPage) nav.append(el('span')); // the arrow stays where it is on every page
        const more = el('button', { type: 'button', className: 'more' }, arrowIcon());
        more.setAttribute('aria-label', 'Weitere Fächer');
        press(more, () => { playSound('page'); shelfPage++; renderShelves(); });
        nav.append(more);
    }
}

function openShelf(id) {
    shelfId = id;
    productPage = 0;
    renderShelves();
    renderProducts();
}

// --- Products of the open shelf ---
function renderProducts() {
    const main = $('shelf');
    const shelf = catalog.shelves.find((s) => s.id === shelfId);
    if (!shelf) { main.replaceChildren(); return; }

    const paged = shelf.products.length > catalog.products_per_page;
    const perPage = paged ? catalog.products_per_page - 1 : catalog.products_per_page;
    if (productPage * perPage >= shelf.products.length) productPage = 0;
    const cells = shelf.products.slice(productPage * perPage, (productPage + 1) * perPage).map(productButton);
    const emptyPlace = () => el('div', {}, el('span'), el('span', { className: 'edge' }));
    if (paged) {
        while (cells.length < perPage) cells.push(emptyPlace());
        const more = el('button', { type: 'button' }, el('span', { className: 'goods' }, arrowIcon()), el('span', { className: 'edge' }));
        more.setAttribute('aria-label', 'Weitere Produkte');
        press(more, () => { playSound('page'); productPage++; renderProducts(); });
        cells.push(more);
    }

    const rows = cells.length <= 3 ? 1 : 2;
    const columns = Math.ceil(cells.length / rows);
    // Empty places keep the shelf boards complete
    while (cells.length < rows * columns) cells.push(emptyPlace());
    main.style.setProperty('--c', shelf.color);
    main.style.setProperty('--rows', rows);
    main.style.setProperty('--columns', columns);
    main.replaceChildren(...cells);
}

function productButton(product) {
    const button = el('button', { type: 'button' },
        el('span', { className: 'goods' }, pictureOf(product)),
        el('span', { className: 'edge' },
            catalog.show_names ? el('span', { className: 'name', textContent: product.name }) : null,
            catalog.show_prices ? el('b', { textContent: formatPrice(product.price_cents) }) : null));
    button.setAttribute('aria-label', `${product.name}, ${formatPrice(product.price_cents)} ${catalog.currency}`);
    press(button, () => { playSound('add'); changeQuantity(product.id, 1); });
    return button;
}

// --- Conveyor belt (cart) ---
function addToBelt(id, quantity) {
    const button = el('button', { type: 'button' });
    press(button, () => { playSound('remove'); changeQuantity(id, -1); });
    belt.set(id, { quantity, button });
    $('beltSurface').append(button);
}

function changeQuantity(id, delta) {
    if (!products.has(id) || VIEWS[state.mode]) return; // the cart of a running payment is fixed
    if (!belt.has(id)) addToBelt(id, 0);
    const item = belt.get(id);
    item.quantity = Math.min(99, item.quantity + delta);
    if (delta > 0) $('beltSurface').style.setProperty('--offset', `${beltOffset -= 60}px`);
    if (item.quantity > 0) {
        renderItem(id);
    } else {
        item.button.remove();
        belt.delete(id);
    }
    afterBeltChange();
}

// Up to three pieces lie there as a pile, from four on the number is added
function renderItem(id) {
    const { quantity, button } = belt.get(id);
    const product = products.get(id);
    const pieces = Math.min(quantity, 3);
    button.replaceChildren(...Array.from({ length: pieces }, (_, i) => {
        const img = pictureOf(product);
        const shift = i - (pieces - 1) / 2;
        img.style.transform = `translate(${shift * 17}%, ${shift * 7}%) scale(${1 - (pieces - 1) * 0.08})`;
        return img;
    }), ...(quantity > 3 ? [el('b', { textContent: quantity })] : []));
    button.setAttribute('aria-label', `${quantity} mal ${product.name}, eins wegnehmen`);
}

function clearBelt() {
    belt.clear();
    $('beltSurface').replaceChildren();
    afterBeltChange();
}

function afterBeltChange() {
    layoutBelt();
    const total = [...belt].reduce((sum, [id, item]) => sum + products.get(id).price_cents * item.quantity, 0);
    $('total').textContent = formatPrice(total);
    $('payButton').disabled = belt.size === 0;
    sessionStorage.setItem('belt', JSON.stringify([...belt].map(([id, item]) => [id, item.quantity])));
}

// Largest size at which everything fits without scrolling
function layoutBelt() {
    const surface = $('beltSurface');
    const width = surface.clientWidth - 16, height = surface.clientHeight - 16, count = Math.max(1, belt.size);
    const [size, rows] = [1, 2, 3, 4]
        .map((r) => [Math.floor(Math.min(height / r, width / Math.ceil(count / r))), r])
        .reduce((best, next) => (next[0] > best[0] ? next : best));
    surface.style.setProperty('--size', `${size}px`);
    surface.style.setProperty('--grid', rows > 1 ? `repeat(${Math.ceil(count / rows)}, 1fr)` : `repeat(auto-fill, ${size}px)`);
}

// --- Catalog: applied at start and again whenever the parents changed something ---
function applyCatalog(next, savedBelt) {
    catalog = next;
    products = new Map(catalog.shelves.flatMap((shelf) => shelf.products).map((product) => [product.id, product]));
    if (!catalog.shelves.some((shelf) => shelf.id === shelfId)) shelfId = catalog.shelves.length ? catalog.shelves[0].id : null;
    renderShelves();
    renderProducts();

    belt.clear();
    $('beltSurface').replaceChildren();
    savedBelt.filter(([id]) => products.has(id)).forEach(([id, quantity]) => {
        addToBelt(id, quantity);
        renderItem(id);
    });
    afterBeltChange();
}

let catalogOutdated = false;
async function refreshCatalog() {
    // Not in the middle of a payment: the server already knows this cart
    if (state.mode !== 'idle' || !$('payment').hidden) { catalogOutdated = true; return; }
    catalogOutdated = false;
    try {
        const next = await (await fetch('/api/catalog')).json();
        applyCatalog(next, [...belt].map(([id, item]) => [id, item.quantity]));
    } catch (error) {
        catalogOutdated = true;
    }
}
socket.on('catalog_changed', refreshCatalog);

// --- Payment ---
const VIEWS = { waiting_for_payment: 'card', waiting_for_pin: 'pin', waiting_for_signature: 'signature' };
let viewTimer = null;
let viewSince = 0;
let paySentAt = 0;

function showPayment(view) {
    clearTimeout(viewTimer);
    viewSince = Date.now();
    $('payment').hidden = !view;
    $('payment').dataset.view = view || '';
    $('cancelButton').hidden = !Object.values(VIEWS).includes(view);
    if (!view && catalogOutdated) refreshCatalog();
}

socket.on('state', (next) => {
    state = next;
    applySettings(state);
    stayAwake();
    // Success and error stay visible for a moment, then the current state takes over
    $('payment').dataset.pay = state.nfc_mode;
    if (!['success', 'error'].includes($('payment').dataset.view)) showPayment(VIEWS[state.mode]);
});

function showError() {
    playSound('error');
    showPayment('error');
    viewTimer = setTimeout(() => showPayment(VIEWS[state.mode]), 1800);
}
socket.on('payment_error', showError);
socket.on('pin_error', showError);

let transactionId = null;
socket.on('payment_success', (data) => {
    transactionId = data.transaction_id;
    clearBelt();
    $('customerPhoto').hidden = !data.card_image_url;
    if (data.card_image_url) $('customerPhoto').src = data.card_image_url;
    $('signature').hidden = !data.signature_data;
    if (data.signature_data) $('signature').src = data.signature_data;
    $('printButton').hidden = !data.can_print;
    $('printButton').disabled = false;
    $('printButton').className = '';
    playSound('paid');
    showPayment('success');
    viewTimer = setTimeout(() => showPayment(VIEWS[state.mode]), state.success_seconds * 1000);
});

press($('payButton'), () => {
    // Children tap twice. Without a card, the second tap would buy everything again before the answer arrives
    if (!socket.connected || VIEWS[state.mode] || Date.now() - paySentAt < 1500) return;
    paySentAt = Date.now();
    if (state.nfc_mode !== 'direct') playSound('pay'); // without a card the chime for the paid purchase follows at once
    socket.emit('start_payment', { cart: [...belt].map(([id, item]) => ({ id, quantity: item.quantity })) });
});
press($('cancelButton'), () => { playSound('remove'); socket.emit('cancel_payment'); });
press($('payment'), (event) => {
    if ($('payment').dataset.view === 'success' && Date.now() - viewSince > 1000 && !event.target.closest('#printButton')) showPayment(VIEWS[state.mode]);
});
press($('printButton'), () => {
    $('printButton').disabled = true;
    socket.emit('request_print_receipt', { transaction_id: transactionId });
});
socket.on('print_result', ({ success, message }) => {
    $('printButton').className = success ? 'done' : 'failed';
    $('printButton').disabled = success; // otherwise try again
    $('printButton').title = message;
    playSound(success ? 'page' : 'error');
});

// Hand scanner: a product tag was held to the terminal, which also plays the beep
socket.on('product_scanned', ({ id }) => changeQuantity(id, 1));

// Barcode scanner: cable, USB receiver or Bluetooth
let lastScan = { code: '', time: 0 };
readScanner((code) => {
    stayAwake();
    if (!socket.connected) return; // would arrive much later, when nobody expects it
    if (code === lastScan.code && Date.now() - lastScan.time < state.scan_pause * 1000) return;
    lastScan = { code, time: Date.now() };
    socket.emit('code_scanned', { code }, ({ result, id }) => {
        if (result === 'captured') playSound('scanner'); // the parents wanted to know this code
        if (result === 'product' && products.has(id)) {
            playSound('scanner');
            if ($('payment').dataset.view === 'success') showPayment(VIEWS[state.mode]); // the next customer is here
            changeQuantity(id, 1);
        } else if (['product', 'unknown'].includes(result) && state.unknown_code === 'sound') {
            playSound('error');
        }
    });
});

// --- Start ---
let connectedBefore = false;
socket.on('connect', () => {
    if (connectedBefore) refreshCatalog(); // changes may have been missed while offline
    connectedBefore = true;
});
addEventListener('resize', () => { renderShelves(); layoutBelt(); });
applyCatalog(catalog, JSON.parse(sessionStorage.getItem('belt') || '[]'));
