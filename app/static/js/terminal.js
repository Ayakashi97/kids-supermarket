const socket = connect();
const stayAwake = setupKiosk('portrait');

let state = { mode: 'idle' };
let nfcActive = false;
let viewTimer = null;
let sleepTimer = null;

const PAYING = ['waiting_for_payment', 'waiting_for_pin', 'waiting_for_signature'];

// --- What to show ---
function viewForState() {
    switch (state.mode) {
        case 'waiting_for_payment':
            // Phones that can't read NFC (iPhone, no HTTPS) show the cards for tapping instead
            return state.nfc_mode === 'web_nfc' && nfcActive ? 'hold' : 'choose';
        case 'waiting_for_pin': return 'pin';
        case 'waiting_for_signature': return 'signature';
        case 'waiting_for_registration': return 'registration';
        default: return state.scanner_mode === 'enabled' ? 'scanner' : 'idle';
    }
}

function show(view) {
    clearTimeout(viewTimer);
    $('views').dataset.view = view;
    const paying = PAYING.includes(state.mode) && !['success', 'error', 'captured'].includes(view);
    $('amount').hidden = !paying;
    $('cancelButton').hidden = !paying;
    if (view === 'signature') resetSignature();
    if (view === 'choose') updateMoreCards();
    wakeUp();
}

function showBriefly(view, seconds) {
    show(view);
    viewTimer = setTimeout(() => show(viewForState()), seconds * 1000);
}

socket.on('state', (next) => {
    const modeChanged = next.mode !== state.mode;
    state = next;
    applySettings(state);
    stayAwake(); // nobody touches the phone when paying by NFC
    $('amount').textContent = state.total_formatted;
    $('registrationText').textContent = state.registration_target === 'product'
        ? 'Produkt-Tag an die Rückseite halten' : 'Neue Karte an die Rückseite halten';
    if (state.mode === 'waiting_for_payment') renderCards();
    if (state.mode === 'waiting_for_pin' && modeChanged) { setPin(''); renderCustomer($('pinCard'), state.card); }
    // Success, error and captured stay for a moment, except when something new begins
    const brief = ['success', 'error', 'captured'].includes($('views').dataset.view);
    if (!brief || (modeChanged && state.mode !== 'idle')) show(viewForState());
});

// --- Customers ---
const EMOJI = /\p{Extended_Pictographic}(?:\p{Emoji_Modifier}|\ufe0f|\u200d\p{Extended_Pictographic})*/u;
function avatar({ name, image_url: imageUrl }) {
    const emoji = name.match(EMOJI);
    return el('span', { className: 'avatar' }, imageUrl ? el('img', { src: imageUrl, alt: '' }) : (emoji ? emoji[0] : name.slice(0, 1).toUpperCase()));
}
function renderCustomer(box, card) {
    box.replaceChildren(...(card ? [avatar(card)] : []));
}
function renderCards() {
    $('cards').replaceChildren(...state.cards.map((card) => {
        const button = el('button', { type: 'button' }, avatar(card),
            card.image_url ? card.name : card.name.replace(EMOJI, '').trim()); // the emoji is already the picture
        // click instead of press: the list can be scrolled
        button.addEventListener('click', () => { playSound('add'); socket.emit('card_selected', { id: card.id }); });
        return button;
    }));
    if (!state.cards.length) $('cards').append(el('p', { textContent: 'Noch keine Karten. Im Eltern-Bereich anlegen.' }));
}

const cardList = $('cards').parentElement;
function updateMoreCards() {
    $('moreCards').hidden = cardList.scrollTop + cardList.clientHeight > cardList.scrollHeight - 30;
}
cardList.addEventListener('scroll', updateMoreCards);
addEventListener('resize', updateMoreCards);
press($('moreCards'), () => { playSound('page'); cardList.scrollBy({ top: cardList.clientHeight * 0.7, behavior: 'smooth' }); });

// --- PIN ---
let pin = '';
function setPin(value) {
    pin = value;
    [...$('pinDots').children].forEach((dot, i) => dot.classList.toggle('on', i < pin.length));
}
['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', 'back'].forEach((key) => {
    if (!key) { $('pinPad').append(el('span')); return; }
    const button = el('button', { type: 'button' });
    if (key === 'back') {
        button.innerHTML = '<svg viewBox="0 0 24 24"><path d="M9 5h12v14H9l-6-7zM13 10l4 4M17 10l-4 4"/></svg>';
        button.setAttribute('aria-label', 'Löschen');
    } else {
        button.textContent = key;
    }
    press(button, () => {
        playSound('add');
        if (key === 'back') { setPin(pin.slice(0, -1)); return; }
        if (pin.length >= 4) return;
        setPin(pin + key);
        if (pin.length === 4) socket.emit('submit_pin', { pin });
    });
    $('pinPad').append(button);
});
socket.on('pin_error', () => { playSound('error'); setPin(''); showBriefly('error', 1.5); });

// --- Signature ---
const canvas = $('signatureCanvas');
const pen = canvas.getContext('2d');
function resetSignature() {
    canvas.width = canvas.clientWidth;
    canvas.height = canvas.clientHeight;
    Object.assign(pen, { lineWidth: 6, lineCap: 'round', lineJoin: 'round', strokeStyle: '#22282c' });
    $('signatureDone').disabled = true;
}
canvas.addEventListener('pointerdown', (event) => {
    canvas.setPointerCapture(event.pointerId);
    pen.beginPath();
    pen.moveTo(event.offsetX, event.offsetY);
});
canvas.addEventListener('pointermove', (event) => {
    if (!canvas.hasPointerCapture(event.pointerId)) return;
    pen.lineTo(event.offsetX, event.offsetY);
    pen.stroke();
    $('signatureDone').disabled = false;
    wakeUp();
});
press($('signatureClear'), () => { playSound('remove'); resetSignature(); });
press($('signatureDone'), () => { playSound('add'); socket.emit('submit_signature', { signature: canvas.toDataURL('image/png') }); });

// --- Results ---
socket.on('payment_success', (data) => {
    playSound('paid');
    renderCustomer($('successCard'), data.card_name ? { name: data.card_name, image_url: data.card_image_url } : null);
    showBriefly('success', state.success_seconds);
});
socket.on('payment_error', () => { playSound('error'); showBriefly('error', 1.8); });
socket.on('card_captured', () => { playSound('success'); showBriefly('captured', 2); });

let scannedTimer = null;
socket.on('product_scanned', (product) => {
    playSound('scanner');
    if (navigator.vibrate) navigator.vibrate([50, 30, 50]);
    wakeUp();
    $('scannedProduct').replaceChildren(pictureOf(product));
    clearTimeout(scannedTimer);
    scannedTimer = setTimeout(() => $('scannedProduct').replaceChildren(), 3000);
});
press($('cancelButton'), () => { playSound('remove'); socket.emit('cancel_payment'); });

// --- NFC: the first start needs a touch, later starts work without if the permission was kept ---
async function startNfc() {
    if (!('NDEFReader' in window) || nfcActive) return;
    try {
        await readNfc((uid) => {
            wakeUp();
            if (navigator.vibrate) navigator.vibrate(50);
            socket.emit('card_tapped', { uid });
        });
        nfcActive = true;
        $('nfcButton').hidden = true;
        if (['choose', 'hold'].includes($('views').dataset.view)) show(viewForState());
    } catch (error) {
        $('nfcButton').hidden = false;
    }
}
document.addEventListener('pointerup', startNfc);
startNfc();

// --- Standby ---
function wakeUp() {
    $('sleep').hidden = true;
    clearTimeout(sleepTimer);
    const seconds = Number(state.screen_timeout);
    if (seconds > 0 && state.mode === 'idle') sleepTimer = setTimeout(() => { $('sleep').hidden = false; }, seconds * 1000);
}
document.addEventListener('pointerdown', wakeUp);
wakeUp();
