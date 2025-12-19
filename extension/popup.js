// Tab Logic
const panels = { 'tab-sum': 'panel-sum', 'id-tab-cook': 'panel-cook', 'tab-pref': 'panel-pref' };
Object.keys(panels).forEach(tabId => {
    document.getElementById(tabId).addEventListener('click', () => {
        Object.values(panels).forEach(p => document.getElementById(p).classList.add('hidden'));
        Object.keys(panels).forEach(t => document.getElementById(t).classList.remove('active'));
        document.getElementById(panels[tabId]).classList.remove('hidden');
        document.getElementById(tabId).classList.add('active');
        if(tabId === 'id-tab-cook') scanCookies();
    });
});

// AI Scan Logic
document.getElementById('scanBtn').addEventListener('click', async () => {
    const btn = document.getElementById('scanBtn');
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    // Check if we are on a valid webpage
    if (!tab.url.startsWith('http')) {
        alert("Cannot analyze internal browser pages. Please go to a website.");
        return;
    }

    btn.innerText = "Analyzing Legal Terms...";
    
    chrome.tabs.sendMessage(tab.id, { action: "get_data" }, (res) => {
        if (chrome.runtime.lastError) {
            btn.innerText = "Analyze Site Safety";
            alert("Error: Please refresh the webpage and try again.");
            return;
        }

        if (res && res.status === "success") {
            btn.innerText = "Analyze Site Safety";
            const data = res.analysis;
            document.getElementById('risk-box').classList.remove('hidden');
            const fill = document.getElementById('risk-fill');
            fill.style.width = (data.risk_score * 10) + "%";
            fill.style.background = data.risk_score > 7 ? "#ff4d4d" : "#00ff88";
            
            document.getElementById('verdict-tag').innerText = data.verdict;
            document.getElementById('analysis-content').innerHTML = `
                <div class="card"><strong>Terms Warning:</strong> ${data.terms_trap}</div>
                <div class="card"><strong>Cookie Risk:</strong> ${data.cookie_verdict}</div>
                <ul style="padding-left:15px; font-size:12px;">
                    ${data.summary.map(s => `<li>${s}</li>`).join('')}
                </ul>
            `;
        }
    });
});

// Cookie Scanner with Error Protection
function scanCookies() {
    chrome.tabs.query({ active: true, currentWindow: true }, ([tab]) => {
        if (!tab.url.startsWith('http')) {
            document.getElementById('cookie-status').innerText = "Cookies not available on this page.";
            return;
        }

        const url = new URL(tab.url);
        
        // Safety check for the Cookies API
        if (!chrome.cookies) {
            document.getElementById('cookie-status').innerText = "Cookie permission not granted.";
            return;
        }

        chrome.cookies.getAll({ domain: url.hostname }, (cookies) => {
            const thirdParty = cookies.filter(c => !c.hostOnly).length;
            document.getElementById('cookie-status').innerHTML = `
                <b>Found:</b> ${cookies.length} Cookies<br>
                <b>Trackers:</b> ${thirdParty} Third-Party<br>
                <b>Security:</b> ${cookies.length > 10 ? 'Risky' : 'Minimal'}
            `;
        });
    });
}