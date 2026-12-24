// Receipt builder in the admin settings: sort, switch and edit the blocks, with live preview

document.addEventListener("DOMContentLoaded", () => {
    const jsonInput = document.getElementById("receipt_layout_json_input");
    const blocksContainer = document.getElementById("receiptBlocksContainer");
    const livePreview = document.getElementById("receiptLivePreview");
    const btnResetLayout = document.getElementById("btnResetReceiptLayout");

    if (!jsonInput || !blocksContainer || !livePreview) return;

    const DEFAULT_LAYOUT = JSON.parse(livePreview.dataset.default);

    // Texts are typed by the user and end up in innerHTML
    const esc = (text) => String(text || "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

    let layoutBlocks = [];

    try {
        const rawJson = jsonInput.value;
        if (rawJson && rawJson.trim().length > 0) {
            layoutBlocks = JSON.parse(rawJson);
        } else {
            layoutBlocks = JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
        }
    } catch (e) {
        console.warn("Failed to parse receipt_layout_json, resetting to default:", e);
        layoutBlocks = JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
    }

    // options: [key, label, kind, default]; kind is 'text', 'check' or the choices of a list.
    // The same defaults apply in receipt.html and printer.py
    const ALIGN = ['align', 'Ausrichtung', { left: 'Links', center: 'Mitte', right: 'Rechts' }, 'center'];
    const BLOCK_TYPES = {
        shop_name: { label: "Ladenname", icon: "🏷️", options: [['symbol', 'Zeichen links und rechts (nur PDF)', 'text', '🛒'], ALIGN] },
        text: { label: "Text", icon: "📝", options: [['content', 'Text', 'text', 'Vielen Dank!'], ALIGN] },
        separator: { label: "Linie", icon: "➖", options: [['style', 'Stil', { dashed: 'Gestrichelt', solid: 'Durchgezogen', blank: 'Nur Abstand' }, 'dashed']] },
        meta: { label: "Nummer und Datum", icon: "🕒", options: [['show_tx_id', 'Bon-Nummer', 'check', true], ['show_datetime', 'Datum und Uhrzeit', 'check', true]] },
        customer: { label: "Kunde", icon: "💳", options: [] },
        items: { label: "Einkauf und Summe", icon: "🛒", options: [['label', 'Wort vor der Summe', 'text', 'SUMME']] },
        signature: { label: "Unterschrift", icon: "🖋️", options: [['title', 'Überschrift', 'text', 'UNTERSCHRIFT KUNDE']] },
        qrcode: { label: "QR-Code", icon: "📱", options: [['caption', 'Text darunter', 'text', 'Scannen für digitalen Bon']] }
    };
    const valueOf = (block, [key, , , fallback]) => (block[key] === undefined ? fallback : block[key]);
    const option = (block, key) => valueOf(block, BLOCK_TYPES[block.type].options.find(([name]) => name === key));

    let draggedIndex = null;

    function saveAndRender() {
        jsonInput.value = JSON.stringify(layoutBlocks);
        renderBlocksList();
        renderLivePreview();
    }

    function renderBlocksList() {
        blocksContainer.innerHTML = "";

        layoutBlocks.forEach((block, index) => {
            const meta = BLOCK_TYPES[block.type];
            if (!meta) return;
            const card = document.createElement("div");
            card.className = "builder-block-card";
            card.draggable = true;
            card.dataset.index = index;

            if (!block.enabled) {
                card.style.opacity = "0.5";
            }

            const eyeIcon = block.enabled 
                ? `<svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>`
                : `<svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>`;

            card.innerHTML = `
                <div class="builder-block-header">
                    <span class="drag-handle" title="Ziehen zum Sortieren">⠿</span>
                    <div class="block-title-group">
                        <span>${meta.icon}</span>
                        <span>${meta.label}${block.type === "text" ? `: ${esc(option(block, "content"))}` : ""}</span>
                    </div>
                    <div class="block-actions">
                        <button type="button" class="btn-toggle" title="${block.enabled ? 'Deaktivieren' : 'Aktivieren'}">
                            ${eyeIcon}
                        </button>
                        <button type="button" class="btn-up" ${index === 0 ? 'disabled' : ''} title="Nach oben">
                            <svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"></line><polyline points="5 12 12 5 19 12"></polyline></svg>
                        </button>
                        <button type="button" class="btn-down" ${index === layoutBlocks.length - 1 ? 'disabled' : ''} title="Nach unten">
                            <svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><polyline points="19 12 12 19 5 12"></polyline></svg>
                        </button>
                        <button type="button" class="btn-opt" title="Optionen">
                            <svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
                        </button>
                        ${block.type !== 'items' ? `<button type="button" class="btn-del" title="Entfernen"><svg width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg></button>` : ''}
                    </div>
                </div>
                <div class="block-options-panel" id="options_panel_${index}" style="display: none;">
                    ${renderBlockOptionsHTML(block)}
                </div>
            `;


            // HTML5 Drag & Drop Listeners
            card.addEventListener("dragstart", (e) => {
                draggedIndex = index;
                card.classList.add("dragging");
                e.dataTransfer.effectAllowed = "move";
            });

            card.addEventListener("dragend", () => {
                card.classList.remove("dragging");
                draggedIndex = null;
            });

            card.addEventListener("dragover", (e) => {
                e.preventDefault();
                e.dataTransfer.dropEffect = "move";
            });

            card.addEventListener("drop", (e) => {
                e.preventDefault();
                if (draggedIndex !== null && draggedIndex !== index) {
                    const movedItem = layoutBlocks.splice(draggedIndex, 1)[0];
                    layoutBlocks.splice(index, 0, movedItem);
                    saveAndRender();
                }
            });

            // Action Button Event Listeners
            card.querySelector(".btn-toggle").addEventListener("click", () => {
                block.enabled = !block.enabled;
                saveAndRender();
            });

            card.querySelector(".btn-up").addEventListener("click", () => {
                if (index > 0) {
                    const tmp = layoutBlocks[index];
                    layoutBlocks[index] = layoutBlocks[index - 1];
                    layoutBlocks[index - 1] = tmp;
                    saveAndRender();
                }
            });

            card.querySelector(".btn-down").addEventListener("click", () => {
                if (index < layoutBlocks.length - 1) {
                    const tmp = layoutBlocks[index];
                    layoutBlocks[index] = layoutBlocks[index + 1];
                    layoutBlocks[index + 1] = tmp;
                    saveAndRender();
                }
            });

            card.querySelector(".btn-opt").addEventListener("click", () => {
                const optPanel = card.querySelector(`#options_panel_${index}`);
                optPanel.style.display = optPanel.style.display === "none" ? "flex" : "none";
            });

            const delBtn = card.querySelector(".btn-del");
            if (delBtn) {
                delBtn.addEventListener("click", () => {
                    layoutBlocks.splice(index, 1);
                    saveAndRender();
                });
            }

            // Options Input Event Listeners
            bindOptionsInputs(card, block);

            blocksContainer.appendChild(card);
        });
    }

    function renderBlockOptionsHTML(block) {
        const { options } = BLOCK_TYPES[block.type];
        if (!options.length) return `<em>Hier gibt es nichts einzustellen.</em>`;
        return options.map((entry) => {
            const [key, label, kind] = entry;
            const value = valueOf(block, entry);
            if (kind === 'check') return `<label class="check"><input type="checkbox" data-option="${key}" ${value ? 'checked' : ''}> ${label}</label>`;
            const field = kind === 'text'
                ? `<input type="text" data-option="${key}" value="${esc(value)}">`
                : `<select data-option="${key}">${Object.entries(kind).map(([id, name]) => `<option value="${id}" ${id === value ? 'selected' : ''}>${name}</option>`).join('')}</select>`;
            return `<label>${label}${field}</label>`;
        }).join('');
    }

    function bindOptionsInputs(card, block) {
        card.querySelectorAll('[data-option]').forEach((input) => {
            input.addEventListener('input', () => {
                block[input.dataset.option] = input.type === 'checkbox' ? input.checked : input.value;
                jsonInput.value = JSON.stringify(layoutBlocks);
                renderLivePreview();
            });
        });
    }

    // Render Real-time Receipt Live Preview
    function renderLivePreview() {
        livePreview.innerHTML = "";

        const shopNameSetting = livePreview.dataset.shop;
        const currency = esc(livePreview.dataset.currency);
        const previewRow = (left, right) => `<div class="preview-row"><span>${left}</span><span>${right}</span></div>`;

        layoutBlocks.forEach(block => {
            if (!block.enabled || !BLOCK_TYPES[block.type]) return;

            const div = document.createElement("div");

            if (block.type === "shop_name") {
                div.className = "preview-header-title";
                div.style.textAlign = option(block, "align");
                div.textContent = `${option(block, "symbol")} ${shopNameSetting} ${option(block, "symbol")}`.trim();
            } else if (block.type === "text") {
                div.className = "preview-text";
                div.style.textAlign = option(block, "align");
                div.textContent = option(block, "content");
            } else if (block.type === "separator") {
                if (block.style === "solid") {
                    div.className = "preview-sep-solid";
                } else if (block.style === "blank") {
                    div.style.height = "1rem";
                } else {
                    div.className = "preview-sep";
                }
            } else if (block.type === "meta") {
                if (option(block, "show_tx_id")) div.innerHTML += previewRow("Bon-Nr:", "#1042");
                if (option(block, "show_datetime")) div.innerHTML += previewRow("Datum:", "20.07.2026") + previewRow("Zeit:", "19:45 Uhr");
            } else if (block.type === "customer") {
                div.innerHTML = previewRow("Kunde:", "Lena 💳");
            } else if (block.type === "items") {
                div.innerHTML = previewRow("2x Apfel", `1,00 ${currency}`) + previewRow("1x Schokolade", `0,90 ${currency}`)
                    + `<div class="preview-sep"></div><strong>${previewRow(`${esc(option(block, "label") || "SUMME")}:`, `1,90 ${currency}`)}</strong>`;
            } else if (block.type === "signature") {
                div.style.textAlign = "center";
                div.style.margin = "0.8rem 0";
                div.innerHTML = `
                    <div style="font-size:0.8rem; font-weight:bold;">${esc(option(block, 'title'))}</div>
                    <div style="height: 35px; margin: 0.3rem auto; width: 80%; display: flex; align-items: flex-end; justify-content: center; font-style: italic; color: #1e293b;">
                        Lena
                    </div>
                `;
            } else if (block.type === "qrcode") {
                div.className = "preview-qr";
                div.innerHTML = `<img src="${livePreview.dataset.qr}" alt="QR-Code"><div>${esc(option(block, "caption"))}</div>`;
            }

            livePreview.appendChild(div);
        });
    }

    function addReceiptBlockType(type) {
        const options = BLOCK_TYPES[type].options.map(([key, , , fallback]) => [key, fallback]);
        layoutBlocks.push({ id: `${type}_${Date.now()}`, type, enabled: true, ...Object.fromEntries(options) });
        saveAndRender();
    }
    document.querySelectorAll("[data-add-block]").forEach((button) => {
        button.addEventListener("click", () => addReceiptBlockType(button.dataset.addBlock));
    });

    btnResetLayout.addEventListener("click", () => {
        if (!confirm("Kassenbon auf den Standard zurücksetzen?")) return;
        layoutBlocks = JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
        saveAndRender();
    });

    // Initial Render
    renderBlocksList();
    renderLivePreview();
});
