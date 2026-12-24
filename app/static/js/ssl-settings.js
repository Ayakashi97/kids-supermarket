// HTTPS settings: warn when the server address does not match the certificate

let selectedFileHostnames = [];

function extractHostFromUrl(urlStr) {
    if (!urlStr) return "";
    urlStr = urlStr.trim();
    if (!urlStr.startsWith("http://") && !urlStr.startsWith("https://")) {
        urlStr = "https://" + urlStr;
    }
    try {
        const u = new URL(urlStr);
        return (u.hostname || "").toLowerCase();
    } catch(e) {
        return urlStr.toLowerCase();
    }
}

function parseCertHostnamesFromPem(pemText) {
    const hostnames = new Set();
    if (!pemText) return [];

    const cnMatches = pemText.match(/CN\s*=\s*([^\s,/]+)/gi);
    if (cnMatches) {
        cnMatches.forEach(m => {
            const parts = m.split("=");
            if (parts.length > 1) {
                const val = parts[1].trim();
                if (val && !val.includes(" ")) hostnames.add(val.toLowerCase());
            }
        });
    }
    const dnsMatches = pemText.match(/DNS:([^\s,/]+)/gi);
    if (dnsMatches) {
        dnsMatches.forEach(m => {
            const parts = m.split(":");
            if (parts.length > 1) {
                const val = parts[1].trim();
                if (val) hostnames.add(val.toLowerCase());
            }
        });
    }

    const b64 = pemText.replace(/-----[^-]+-----/g, "").replace(/\s+/g, "");
    if (b64) {
        try {
            const binaryStr = atob(b64);
            const domainRegex = /([a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}|\b(?:\d{1,3}\.){3}\d{1,3}\b/g;
            let match;
            while ((match = domainRegex.exec(binaryStr)) !== null) {
                const str = match[0].toLowerCase();
                if (!str.startsWith("2.5.") && !str.endsWith(".0") && str.length > 3) {
                    hostnames.add(str);
                }
            }
        } catch(e) {
            console.warn("Base64 DER parse skip:", e);
        }
    }
    return Array.from(hostnames);
}

function getValidCertHosts() {
    if (selectedFileHostnames.length > 0) return selectedFileHostnames;
    return $("ssl_settings_form").dataset.certHosts.split(",").map((h) => h.trim().toLowerCase()).filter(Boolean);
}

// Hosts of the certificate if the entered address is not one of them, otherwise null
function mismatchingHosts() {
    const hosts = getValidCertHosts();
    const entered = extractHostFromUrl($("base_url").value);
    return entered && hosts.length > 0 && !hosts.includes(entered) ? hosts : null;
}

function checkBaseUrlMatch() {
    const hosts = mismatchingHosts();
    $("base_url_mismatch").hidden = !hosts;
    if (hosts) $("base_url_mismatch").textContent = `Das Zertifikat gilt nur für: ${hosts.join(", ")}`;
}

$("base_url").addEventListener("input", checkBaseUrlMatch);
$("ssl_cert_file").addEventListener("change", async ({ target }) => {
    selectedFileHostnames = target.files[0] ? parseCertHostnamesFromPem(await target.files[0].text()) : [];
    checkBaseUrlMatch();
});
$("ssl_settings_form").addEventListener("submit", (event) => {
    if (mismatchingHosts() && !confirm("Die Adresse passt nicht zum Zertifikat. Der Browser wird warnen. Trotzdem speichern?")) {
        event.preventDefault();
    }
});
checkBaseUrlMatch();
