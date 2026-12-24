// Forms in the admin area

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
        field.querySelector('small').textContent = 'Jetzt an das Terminal-Handy halten …';
        socket.emit('start_registration', { target: field.dataset.target });
        if ('NDEFReader' in window) readNfc((uid) => { if (waiting) socket.emit('card_tapped', { uid }); }).catch(() => {});
    });
    socket.on('card_captured', ({ uid }) => {
        if (!waiting) return;
        input.value = uid;
        setWaiting(false);
        field.querySelector('small').textContent = 'Erkannt. Jetzt speichern.';
    });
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
