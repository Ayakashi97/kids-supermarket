// Forms in the admin area

// --- Messages below the top bar: good news leaves by itself, everything else stays until it is closed ---
function setupMessage(message) {
    if (message.classList.contains('success')) { setTimeout(() => message.remove(), 3000); return; }
    const close = el('button', { type: 'button', textContent: '×' });
    close.setAttribute('aria-label', 'Schließen');
    close.addEventListener('click', () => message.remove());
    message.append(close);
}
function showMessage(text, category = 'success') {
    const message = el('p', { className: `flash ${category}` }, el('span', { textContent: text }));
    $('messages').replaceChildren(message);
    setupMessage(message);
}
[...$('messages').children].forEach(setupMessage);

// --- Settings that save themselves ---
let leaving = false; // on purpose, so no question about unsaved changes
let lastSave = Promise.resolve();
// One after the other, otherwise quick taps could overtake each other and the wrong one stays
const saveSetting = (name, value) => (lastSave = lastSave.then(() => sendSetting(name, value)));
async function sendSetting(name, value) {
    try {
        // keepalive: a tap on a link right after typing must not cancel it
        const answer = await fetch('/admin/settings', { method: 'POST', body: new URLSearchParams({ [name]: value }), keepalive: true });
        if (answer.redirected) { leaving = true; location.href = answer.url; return false; } // logged out meanwhile
        if (answer.ok) { showMessage('Gespeichert'); return true; }
        showMessage(answer.status === 400 ? await answer.text() : 'Das hat nicht geklappt. Bitte nochmal versuchen.', 'danger');
    } catch (error) {
        showMessage('Keine Verbindung. Das ist nicht gespeichert.', 'danger');
    }
    return false;
}
document.querySelectorAll('form[data-autosave]').forEach((form) => {
    form.addEventListener('submit', (event) => event.preventDefault());
    form.addEventListener('change', async ({ target }) => {
        const field = target.type === 'color' ? target.closest('label').querySelector('[type=radio]') : target;
        const { name, value, defaultValue } = field;
        const typed = field.type !== 'radio';
        if (typed) field.defaultValue = value; // on its way, so leaving now needs no question
        const saved = await saveSetting(name, value.trim());
        if (typed && !saved) field.defaultValue = defaultValue;
        if (field.type === 'radio') {
            // The choice always shows what is really saved
            form.querySelectorAll(`[name=${name}]`).forEach((radio) => {
                if (saved) radio.defaultChecked = radio === field; else radio.checked = radio.defaultChecked;
            });
            showDependent(form);
        }
        if (!saved) return;
        document.querySelectorAll(`[data-show=${name}]`).forEach((node) => { node.textContent = value.trim(); });
        if (name === 'shop_color') document.body.style.setProperty('--shop', value);
        const receipt = $('receiptLivePreview');
        if (receipt && ['shop_name', 'currency'].includes(name)) {
            receipt.dataset[name === 'shop_name' ? 'shop' : 'currency'] = value.trim();
            receipt.dispatchEvent(new Event('refresh'));
        }
    });
});

// Parts that only matter for some choices: data-for lists the values
function showDependent(form) {
    const chosen = [...form.querySelectorAll('input:checked')].map((input) => input.value);
    form.querySelectorAll('[data-for]').forEach((part) => { part.hidden = !part.dataset.for.split(' ').some((value) => chosen.includes(value)); });
}
document.querySelectorAll('form[data-autosave]').forEach((form) => {
    form.addEventListener('change', () => showDependent(form));
    showDependent(form);
});

// --- Ask before typed changes get lost ---
// Compared by content, because photos, emojis, scanned codes and the receipt change without an input event
const content = (form) => JSON.stringify([...new FormData(form)].map(([key, value]) => [key, value.name ?? value]));
const watched = new Map([...document.querySelectorAll('main form[method=post]:not([data-confirm])')].map((form) => [form, content(form)]));
const unsaved = (sent) => !leaving && ([...watched].some(([form, before]) => form !== sent && content(form) !== before)
    // Refused or not sent
    || [...document.querySelectorAll('form[data-autosave] .field > input')].some((input) => input.value !== input.defaultValue));
const mayLeave = (sent) => {
    if (unsaved(sent) && !confirm('Du hast etwas geändert und noch nicht gespeichert. Trotzdem weiter?')) return false;
    leaving = true;
    return true;
};
document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link || link.target || link.hasAttribute('download') || event.defaultPrevented) return;
    document.activeElement.blur(); // saves the text field that was just typed in, not every browser does that by itself
    if (link.closest('.actions')) leaving = true; // "Abbrechen"
    if (!mayLeave()) event.preventDefault();
});
document.addEventListener('submit', (event) => {
    if (event.defaultPrevented) return;
    if (event.target.dataset.confirm) leaving = true; // was already asked
    if (!mayLeave(event.target)) event.preventDefault();
});
addEventListener('beforeunload', (event) => { if (unsaved()) event.preventDefault(); });
addEventListener('pageshow', () => { leaving = false; }); // back from the next page

document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => { if (!confirm(form.dataset.confirm)) event.preventDefault(); });
});

// --- Own color next to the offered ones ---
document.querySelectorAll('.colors .own').forEach((own) => {
    const [radio, picker] = own.querySelectorAll('input');
    picker.addEventListener('input', () => {
        radio.value = picker.value;
        radio.checked = true;
        own.style.setProperty('--c', picker.value);
        own.classList.add('set');
    });
});

// --- Emoji picker ---
document.querySelectorAll('.emoji').forEach((picker) => {
    const input = picker.querySelector('input');
    const choose = (emoji) => {
        picker.querySelector('output').textContent = emoji;
        input.value = emoji;
        const placeholder = document.querySelector('.photo .preview span');
        if (placeholder) placeholder.textContent = emoji;
    };
    picker.addEventListener('click', (event) => {
        if (!event.target.matches('button')) return;
        choose(event.target.textContent);
        picker.open = false;
    });
    input.addEventListener('input', () => choose(input.value));
});

// --- Photo field: removes the background right here in the browser, the server only stores the result ---
document.querySelectorAll('.photo').forEach((field) => {
    const input = field.querySelector('input[type=file]');
    const preview = field.querySelector('.preview');
    const strength = field.querySelector('.strength');
    const message = field.querySelector('.photo-message');
    const removeButton = field.querySelector('[data-remove-photo]');
    const removeInput = field.querySelector('[name=remove_photo]');
    const submit = field.closest('form').querySelector('.actions button');
    let original = null; // chosen file
    let bitmap = null;

    const setFile = (file) => {
        const transfer = new DataTransfer();
        if (file) transfer.items.add(file);
        input.files = transfer.files;
    };
    const showPicture = (src) => {
        preview.replaceChildren(src ? el('img', { src, alt: 'Vorschau' }) : el('span', { textContent: placeholder() }));
        removeButton.hidden = !src;
    };
    const placeholder = () => {
        const emoji = document.querySelector('[name=emoji]');
        return emoji ? emoji.value : ($('name').value || '?').slice(0, 1).toUpperCase();
    };

    async function update() {
        const value = strength ? Number(strength.querySelector('input').value) : 0;
        message.textContent = '';
        if (!value) { // keep the photo as it is
            setFile(original);
            showPicture(URL.createObjectURL(original));
            return;
        }
        submit.disabled = true;
        const { canvas, rest } = cutOut(bitmap, value);
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
        setFile(new File([blob], 'foto.png', { type: 'image/png' }));
        showPicture(URL.createObjectURL(blob));
        if (rest !== null && rest < 0.03) message.textContent = 'Fast alles ist weg. Regler nach links schieben.';
        if (rest !== null && rest > 0.85) message.textContent = 'Hintergrund nicht erkannt. Regler nach rechts schieben oder auf buntem Papier fotografieren.';
        submit.disabled = false;
    }

    input.addEventListener('change', async () => {
        if (!input.files[0]) { setFile(original); return; } // dialog cancelled: keep the last choice
        const file = input.files[0];
        try {
            bitmap = await createImageBitmap(file);
        } catch (error) {
            setFile(null);
            message.textContent = 'Dieses Foto kann nicht gelesen werden. Bitte als JPEG oder PNG speichern.';
            return;
        }
        original = file;
        removeInput.value = '0';
        if (strength) strength.hidden = false;
        update();
    });
    if (strength) strength.querySelector('input').addEventListener('change', update);
    removeButton.addEventListener('click', () => {
        original = null;
        setFile(null);
        removeInput.value = '1';
        if (strength) strength.hidden = true;
        message.textContent = '';
        showPicture(null);
    });
});

// --- Read an NFC tag with the terminal phone, or with this device if it can ---
document.querySelectorAll('.nfc').forEach((field) => {
    const input = field.querySelector('input');
    const button = field.querySelector('button');
    const socket = connect();
    let waiting = false;
    const setWaiting = (value) => {
        waiting = value;
        button.textContent = value ? 'Abbrechen' : 'Einlesen';
    };

    button.addEventListener('click', () => {
        if (waiting) {
            socket.emit('cancel_registration');
            setWaiting(false);
            return;
        }
        setWaiting(true);
        field.querySelector('small').textContent = field.dataset.target === 'product'
            ? 'Jetzt an der Kasse scannen oder an das Terminal-Handy halten …' : 'Jetzt an das Terminal-Handy halten …';
        socket.emit('start_registration', { target: field.dataset.target });
        if ('NDEFReader' in window) readNfc((uid) => { if (waiting) socket.emit('card_tapped', { uid }); }).catch(() => {});
    });
    socket.on('card_captured', ({ uid }) => {
        if (!waiting) return;
        input.value = uid;
        setWaiting(false);
        field.querySelector('small').textContent = 'Erkannt. Jetzt speichern.';
    });
    // Enter from a scanner that types right into the field must not save a half-finished form
    input.addEventListener('keydown', (event) => { if (event.key === 'Enter') event.preventDefault(); });
    // The scanner can also be connected to this device
    if (field.dataset.target === 'product') {
        readScanner((code) => {
            if (waiting) { socket.emit('code_scanned', { code }); return; }
            input.value = code;
            field.closest('details').open = true;
            field.querySelector('small').textContent = 'Erkannt. Jetzt speichern.';
        });
    }
    const stop = (message) => {
        if (!waiting) return;
        setWaiting(false);
        field.querySelector('small').textContent = message;
    };
    socket.on('registration_refused', ({ message }) => stop(message));
    // A purchase at the cashier takes over the terminal
    const interrupted = () => stop('An der Kasse wurde gerade bezahlt. Bitte nochmal auf „Einlesen“ tippen.');
    socket.on('state', ({ mode }) => { if (mode.startsWith('waiting') && mode !== 'waiting_for_registration') interrupted(); });
    socket.on('payment_success', interrupted);
});

// --- Live test of the scanner ---
if ($('scanTest')) {
    const socket = connect();
    socket.on('code_read', ({ code, product }) => {
        $('scanTest').classList.add('ok');
        $('scanTest').textContent = product ? `Klappt: ${product}` : `Klappt. Den Code ${code} kennt noch kein Produkt.`;
    });
    readScanner((code) => socket.emit('code_scanned', { code })); // connected to this device
}

// --- Stickers ---
if ($('labels')) {
    const sheet = $('labels');
    $('labelOptions').addEventListener('change', ({ target }) => {
        sheet.dataset[target.name.replace('label_', '')] = target.value;
    });
    // Copies are only visible on paper
    const setCount = (sticker, count) => {
        const label = sticker.querySelector('.label');
        sticker.querySelectorAll('.copy').forEach((copy) => copy.remove());
        for (let i = 1; i < count; i++) {
            const copy = label.cloneNode(true);
            copy.classList.add('copy');
            sticker.append(copy);
        }
        sticker.classList.toggle('none', count === 0);
        sticker.querySelector('output').textContent = count;
    };
    sheet.addEventListener('click', ({ target }) => {
        if (!target.dataset.step) return;
        const sticker = target.closest('.sticker');
        setCount(sticker, Math.min(50, Math.max(0, Number(sticker.querySelector('output').textContent) + Number(target.dataset.step))));
    });
    document.querySelectorAll('[data-count]').forEach((button) => button.addEventListener('click', () => {
        sheet.querySelectorAll('.sticker').forEach((sticker) => setCount(sticker, Number(button.dataset.count)));
    }));
    $('printLabels').addEventListener('click', () => print());
}
