// Helpers for cashier, terminal and admin

const $ = (id) => document.getElementById(id);

function el(tag, props = {}, ...children) {
    const { style, dataset, ...rest } = props;
    const node = Object.assign(document.createElement(tag), rest);
    Object.entries(style || {}).forEach(([key, value]) => node.style.setProperty(key, value));
    Object.assign(node.dataset, dataset);
    node.append(...children.filter((child) => child !== null && child !== undefined));
    return node;
}

// Reacts when the finger lands. Small children wobble and drag, and browsers then drop the click.
function press(button, action) {
    let last = 0;
    const run = (event) => {
        if (button.disabled || Date.now() - last < 100) return;
        last = Date.now();
        action(event);
    };
    button.addEventListener('pointerdown', (event) => { if (event.button === 0) run(event); });
    button.addEventListener('click', (event) => { if (event.detail === 0) run(event); }); // keyboard, screen reader
}

// --- Sounds ---
let audio = null;
function unlockAudio() {
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) return null;
    audio = audio || new Context();
    if (audio.state === 'suspended') audio.resume().catch(() => {});
    return audio;
}
['pointerdown', 'pointerup', 'keydown'].forEach((type) => document.addEventListener(type, unlockAudio));

// name: [wave, volume, gap between notes, length, frequencies]
const SOUNDS = {
    add: ['sine', 0.3, 0.05, 0.1, [880, 1320]],
    remove: ['sine', 0.25, 0.06, 0.12, [600, 300]],
    page: ['sine', 0.2, 0, 0.08, [660]],
    pay: ['sine', 0.35, 0.08, 0.15, [523, 659, 880]],
    paid: ['triangle', 0.4, 0.12, 0.6, [1319, 1760]], // short bright double chime like at a real card terminal
    success: ['triangle', 0.4, 0.1, 0.28, [523, 659, 784, 1047]],
    error: ['sawtooth', 0.25, 0.15, 0.18, [220, 180]],
    scanner: ['square', 0.18, 0, 0.09, [1900]],
};
let volume = 1;
function playSound(name) {
    const ctx = unlockAudio();
    if (!ctx || !volume) return;
    const [type, loudness, gap, length, notes] = SOUNDS[name];
    notes.forEach((frequency, i) => {
        const start = ctx.currentTime + i * gap;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = type;
        osc.frequency.value = frequency;
        gain.gain.setValueAtTime(loudness * volume, start);
        gain.gain.exponentialRampToValueAtTime(0.001, start + length);
        osc.connect(gain).connect(ctx.destination);
        osc.start(start);
        osc.stop(start + length);
    });
}

// --- Fullscreen behaviour of cashier and terminal. Returns a function that keeps the screen on ---
let awakeMinutes = 10;
function setupKiosk(orientation) {
    // No going back by accident
    history.pushState(null, '', location.href);
    addEventListener('popstate', () => history.pushState(null, '', location.href));
    document.addEventListener('touchstart', (event) => {
        const x = event.touches[0].clientX;
        if ((x < 25 || x > innerWidth - 25) && !event.target.closest('button, a, input')) event.preventDefault();
    }, { passive: false });
    document.addEventListener('contextmenu', (event) => event.preventDefault());

    // Screen stays on until some time after the last touch or payment
    let wakeLock = null;
    let timer = null;
    const app = window.SupermarktApp; // the Android app keeps the screen on without HTTPS
    const stayAwake = async () => {
        clearTimeout(timer);
        if (app) app.keepAwake(true);
        if (awakeMinutes) timer = setTimeout(() => { if (wakeLock) wakeLock.release(); if (app) app.keepAwake(false); }, awakeMinutes * 60 * 1000);
        if (wakeLock || !navigator.wakeLock) return;
        try {
            wakeLock = await navigator.wakeLock.request('screen');
            wakeLock.addEventListener('release', () => { wakeLock = null; });
        } catch (error) {
            wakeLock = null;
        }
    };
    const lockOrientation = () => {
        if (screen.orientation && screen.orientation.lock) screen.orientation.lock(orientation).catch(() => {});
    };
    const wake = () => { stayAwake(); lockOrientation(); };
    document.addEventListener('pointerdown', wake);
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') wake(); });
    wake();
    return stayAwake;
}

// Settings that cashier and terminal share. They come with every state, so changes apply without a reload
function applySettings(state) {
    volume = { off: 0, quiet: 0.3, normal: 1 }[state.sound];
    awakeMinutes = state.awake_minutes;
    document.body.style.setProperty('--shop', state.shop_color);
    // The simulator is part of the page
    if (state.mode === 'idle' && state.simulator !== !!document.querySelector('.simulator')) location.reload();
}

// Connects to the server and shows the "no connection" sign while it is unreachable
function connect() {
    const socket = io();
    socket.on('connect', () => document.body.classList.remove('offline'));
    socket.on('disconnect', () => document.body.classList.add('offline'));
    socket.on('connect_error', () => document.body.classList.add('offline'));
    return socket;
}

// --- Web NFC (Android Chrome, needs HTTPS) ---
async function readNfc(onTag) {
    const reader = new NDEFReader();
    await reader.scan();
    reader.onreading = ({ serialNumber, message }) => {
        let uid = serialNumber || '';
        for (const record of (message && message.records) || []) {
            if (uid) break;
            if (record.data) uid = new TextDecoder().decode(record.data).trim();
        }
        if (uid) onTag(uid);
    };
}

// --- Barcode scanner: types the code like a keyboard, usually followed by Enter ---
function readScanner(onCode) {
    let code = '';
    let timer = null;
    let lastKey = 0;
    const finish = () => {
        clearTimeout(timer);
        const read = code;
        code = '';
        if (read.length < 4) return;
        document.activeElement.blur(); // typing puts a frame around the button touched last
        onCode(read);
    };
    document.addEventListener('keydown', (event) => {
        if (event.ctrlKey || event.altKey || event.metaKey) return;
        if (event.target.closest('textarea, select, input:not([type=radio], [type=checkbox], [type=range], [type=file])')) return;
        const ends = event.key === 'Enter' || event.key === 'Tab';
        if (!ends && event.key.length !== 1) return;
        // Enter, Tab and space without a code before: a person at a keyboard
        if (!code && (event.key === ' ' || (ends && Date.now() - lastKey > 500))) return;
        // Otherwise Enter would press the button touched last and put that product on the belt again
        event.preventDefault();
        lastKey = Date.now();
        if (ends) { finish(); return; }
        code += event.key;
        clearTimeout(timer);
        timer = setTimeout(finish, 300); // some scanners send no Enter
    });
}

if ('serviceWorker' in navigator) {
    addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}));
}
