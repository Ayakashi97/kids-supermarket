# Kinder-Supermarkt (Kids Supermarket Play System)

## Project Overview
A play supermarket system designed for children aged 3+.
It consists of a tablet-based cashier UI (Flask web app), a single Raspberry Pi backend server (Pi #1),
and an old smartphone (Android/iPhone) acting as the NFC card reader terminal and display via Web NFC & PWA mode.

## Language
- UI language: **German** (all product names, buttons, messages in German)
- Code language: **English** (variables, functions, comments)

## Tech Stack
- **Backend**: Python 3.11+, Flask, Flask-SocketIO
- **Frontend**: HTML + Vanilla CSS + Vanilla JS (no frameworks)
- **Communication**: WebSockets (Flask-SocketIO) for real-time updates between tablet and smartphone terminal
- **Database**: SQLite via SQLAlchemy (for products, categories, transactions, customer cards, settings)
- **Orientation**: Terminal locked to **Portrait** (`portrait`); Cashier UI locked to **Landscape** (`landscape`) with kid-friendly **Pagination** (no scrolling)
- **Printer**: Epson TM-series USB thermal receipt printer (via `python-escpos`) + Printable PDF Exporter
- **NFC Reader**: Smartphone Web NFC API (`window.NDEFReader` on Android Chrome with `localStorage` activation persistence) OR Touchscreen Card Selector (iOS Safari / Fallback) OR any external reader that calls `/api/nfc_tap`. Also supports scanning NFC tags assigned to products into the cart while idle (`scanner_mode`).
- **Barcode Scanner**: any HID scanner (cable, USB receiver, Bluetooth) paired with the cashier tablet by its OS. It types like a keyboard: `readScanner()` in `shared.js` collects the keys, socket event `code_scanned` → `handle_code()` answers the sending screen. Stickers carry `product_code(id)` (valid in-store EAN-13), real packaging is stored in `Product.nfc_uid`.
- **PWA**: Dual Web App Manifests (`manifest.json` for Cashier App, `manifest-terminal.json` for Terminal App) + Service Worker (`sw.js`) for full-screen "Add to Home Screen" on iOS & Android
- **Containerization**: Docker + Docker Compose (multi-service)
- **Configuration**: Dynamic Shop Name (`shop_name`), categories, card photos, receipt layouts, scanner mode, and settings via admin panel (stored in SQLite)

## Hardware Architecture
```
[Tablet / Browser (Cashier)] <──HTTP/WebSocket──> [Raspberry Pi #1: Backend Server] <──HTTP/WebSocket──> [Smartphone (Terminal PWA + Web NFC)]
                                                            │
                                                  [USB Thermal Printer]
```

- **Raspberry Pi #1**: Runs the Flask backend + Docker Compose stack (Port `5050` or `5000`)
- **Tablet**: Browser pointing to `http://<pi1-ip>:5050` — acts as the cashier display in landscape mode with pagination system (Installable PWA "Supermarkt Kasse")
- **Smartphone (Android / iPhone)**: Opens `http://<pi1-ip>:5050/terminal` in portrait mode as a PWA (Installable PWA "Supermarkt Terminal").
  On Android Chrome, it reads NFC cards directly via built-in Web NFC (`NDEFReader`). On iOS / non-WebNFC devices, it acts as an interactive touchscreen terminal with card selection buttons and full-screen animations.
- **USB Thermal Printer**: Connected to Raspberry Pi #1 via USB

## Key Rules & Conventions
- **Kid-friendly UI first**: Usable without reading. Cashier and terminal show pictures, prices and icons only (names optional); every icon button has a German `aria-label`
- **Touch**: Use `press()` from `shared.js` for buttons used by children; it reacts when the finger lands
- **Payment state lives on the server** (`server_state`), changed only through `set_state()`, sent to all screens as the `state` event. Every NFC reader goes through `handle_tap(uid)`
- **Admin changes** reach the cashier through `catalog_changed` (sent after every admin POST)
- **Settings**: defaults, allowed values and access live in `app/settings.py`. A new setting also needs a field in `admin/settings.html` and a line in `docs/handbuch.md`; `tests/test_settings.py` checks both
- **Screens follow settings without a reload**: shared ones arrive with the `state` event (`applySettings()` in `shared.js`), the rest with the catalog
- **Database changes**: new columns need NULL or a default, see the list in `prepare_database()` in `app/seed.py`. A new photo folder also belongs in `app/services/backup.py`
- **No small text**: Minimum font size 18px everywhere in the cashier UI
- **No scrolling for kids on Cashier UI**: Fixed height/width with one large arrow for the next page; the belt always shows everything
- **Orientation Enforcement**: Terminal is locked to Portrait mode; Cashier is locked to Landscape mode.
- **Dynamic Categories**: Admin can add, edit, hide, sort and delete categories with emoji and color
- **Dynamic Naming**: The supermarket name (`shop_name`) is dynamically fetched from settings and rendered across Cashier, Terminal, Receipts, Admin, and page titles
- **Safe Area Spacing**: Top and bottom breathable margins/padding (`env(safe-area-inset-top)` / `env(safe-area-inset-bottom)`) so no UI element is cut off by camera notches or screen edges
- **Sounds**: Use browser Web Audio API for synthesized feedback sounds (success fanfare, item add beep, error buzz)
- **Admin panel** is at `/admin` — mobile-first responsive design, protected by a touchscreen **PIN-Pad** (default: `1234`)
- **All monetary values** are stored as integers (cents), displayed formatted (e.g. `1,50 €`)
- **Receipts**: Printed in German via USB ESC/POS thermal printer + exported/viewed as PDF (`/receipt/<tx_id>`)
- **Error handling**: All errors shown in a friendly, large, colorful dialog — never raw tracebacks
- **Offline-first**: The system must work without internet access
- **No TypeScript, no React, no Node.js** — plain Python + HTML/CSS/JS only

## File Structure
```
supermarket/
├── GEMINI.md                  ← You are here
├── PLAN.md                    ← Full architecture & implementation plan
├── docker-compose.yml
├── .env.example
├── .gitignore
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── run.py                 ← Entry point
│   ├── config.py              ← Config from env vars
│   ├── models.py              ← SQLAlchemy models (Product, Category, Card, Transaction, TransactionItem, Setting)
│   ├── db.py                  ← DB init & helpers
│   ├── seed.py                ← Initial products, categories & test cards seeding
│   ├── routes/
│   │   ├── cashier.py         ← Cashier UI, PDF receipt, PWA manifests & SW routes
│   │   ├── admin.py           ← Admin panel routes & category management
│   │   └── api.py             ← REST API & /api/nfc_tap webhook
│   ├── services/
│   │   ├── images.py          ← Photo upload: validate, rotate, shrink, delete
│   │   ├── printer.py         ← Receipt printing via python-escpos
│   │   ├── qr_generator.py    ← QR codes as data URLs
│   │   └── socket_events.py   ← Payment state, NFC taps, live updates
│   ├── static/
│   │   ├── manifest*.json     ← PWA manifests for cashier, terminal and admin
│   │   ├── sw.js              ← Service worker (network first)
│   │   ├── vendor/            ← Socket.IO client, stored locally
│   │   ├── css/               ← main.css (base, kiosk, cashier), terminal.css, admin.css
│   │   ├── js/
│   │   │   ├── shared.js      ← press(), sounds, kiosk mode, Web NFC, connection
│   │   │   ├── images.js      ← Emoji pictures and background removal
│   │   │   ├── cashier.js, terminal.js, admin.js
│   │   │   └── receipt-builder.js, ssl-settings.js
│   │   └── images/            ← Icons; products/ and cards/ hold uploads
│   └── templates/
│       ├── base.html, cashier.html, terminal.html, receipt.html
│       ├── _kiosk_extras.html ← "No connection" sign and simulator
│       └── admin/             ← One page per area, shared form fields in _fields.html
├── tests/
└── docs/
    ├── setup.md               ← Complete Raspberry Pi OS & Smartphone setup guide
    ├── HTTPS_SETUP.md
    └── DEV_MODE.md            ← Simulator, local start and tests
```
