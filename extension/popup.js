document.addEventListener('DOMContentLoaded', async () => {
    const themeSwitch = document.getElementById('theme_switch');

    // --- THEME HANDLING ---
    function applyTheme(theme) {
        if (theme === 'dark') {
            document.body.classList.add('dark');
            themeSwitch.checked = true;
        } else {
            document.body.classList.remove('dark');
            themeSwitch.checked = false;
        }
    }

    themeSwitch.addEventListener('change', () => {
        const newTheme = themeSwitch.checked ? 'dark' : 'light';
        chrome.storage.local.set({ theme: newTheme }, () => {
            applyTheme(newTheme);
        });
    });

    // --- UI Toggles ---
    const tabs = document.querySelectorAll('.tab');
    const contents = document.querySelectorAll('.content');
    tabs.forEach(tab => tab.addEventListener('click', () => {
        tabs.forEach(t => t.classList.remove('active'));
        contents.forEach(c => c.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(tab.dataset.target).classList.add('active');
    }));

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab) return;
    const hostname = new URL(tab.url).hostname;
    document.getElementById('currentSite').textContent = hostname;

    const verify = document.getElementById('btnVerify');
    function loadDashboard() {
        verify.hidden = true;
        verify.style.display = 'none';
        const statusValue = document.getElementById('statusValue');
        const logContainer = document.getElementById('actionLog');

        // 1. Reset UI to a clean slate
        statusValue.textContent = 'Scanning...';
        statusValue.className = 'value';
        logContainer.innerHTML = '<span style="color:#aaa; font-style:italic;">No actions yet...</span>';
        document.getElementById('reviewCard').style.display = 'none';
        document.getElementById('policyCard').style.display = 'none';
        document.getElementById('termsCard').style.display = 'none';
        document.getElementById('cookieCount').textContent = '-';

        // 2. Fetch and render fresh data
        if (chrome.cookies) {
            chrome.cookies.getAll({ url: tab.url }, (cookies) => {
                document.getElementById('cookieCount').textContent = cookies ? cookies.length : 0;
            });
        }

        chrome.storage.local.get([hostname, hostname + "_policy", hostname + "_terms"], (data) => {
            const siteData = data[hostname];
            if (siteData) {
                if (siteData.status === "pending_review") {
                    document.getElementById('reviewCard').style.display = 'block';
                    document.getElementById('reviewSummary').textContent = siteData.summary;
                    statusValue.textContent = "Waiting for You";
                    statusValue.classList.add('status-warning');
                } else if (siteData.status === 'user_verified') {
                    statusValue.textContent = 'Confirmed by you';
                    statusValue.classList.add('status-success');
                } else {
                    statusValue.textContent = siteData.status === 'blocked' ? 'Action blocked'
                        : siteData.status === 'options_opened' ? 'Settings opened' : 'Unverified';
                    statusValue.classList.add('status-warning');
                    if (siteData.status === 'unverified' && siteData.feedback) {
                        verify.hidden = false;
                        verify.style.display = 'block';
                        verify.onclick = async () => {
                            const current = (await chrome.storage.local.get(hostname))[hostname];
                            if (current?.status !== 'unverified' || current.timestamp !== siteData.timestamp) {
                                loadDashboard();
                                return;
                            }
                            verify.disabled = true;
                            const { feedback, ...record } = current;
                            await chrome.storage.local.set({ [hostname]: { ...record, status: 'user_verified' } });
                            chrome.runtime.sendMessage({ type: 'SEND_FEEDBACK', payload: feedback });
                            loadDashboard();
                        };
                    }
                }
                
                if (siteData.actionLog && siteData.actionLog.length > 0) {
                    logContainer.innerHTML = "";
                    siteData.actionLog.forEach(log => {
                        const div = document.createElement('div');
                        div.textContent = log;
                        logContainer.appendChild(div);
                    });
                } else if (siteData.summary) {
                    logContainer.textContent = siteData.summary;
                }
            }

            const policyData = data[hostname + "_policy"];
            if (policyData) {
                const card = document.getElementById('policyCard');
                const scoreEl = document.getElementById('policyScore');
                card.style.display = 'block';
                
                const score = policyData.score;
                scoreEl.textContent = score + "/100";
                
                card.className = 'card'; // Reset classes
                scoreEl.className = 'value';
                
                if (score >= 80) {
                    card.classList.add('risk-low');
                    scoreEl.classList.add('risk-low');
                } else if (score >= 50) {
                    card.classList.add('risk-medium');
                    scoreEl.classList.add('risk-medium');
                } else {
                    card.classList.add('risk-high');
                    scoreEl.classList.add('risk-high');
                }

                document.getElementById('policyRisk').textContent = policyData.risk_level;
                document.getElementById('policyText').innerHTML = policyData.summary.replace(/\n/g, '<br>');
            }

            const termsData = data[hostname + "_terms"];
            if (termsData) {
                const card = document.getElementById('termsCard');
                card.style.display = 'block';

                document.getElementById('termsRisk').textContent = termsData.risk_level;
                document.getElementById('termsSummary').innerHTML = termsData.summary.replace(/\n/g, '<br>');
                
                const keyPointsEl = document.getElementById('termsKeyPoints');
                keyPointsEl.innerHTML = "";
                if (termsData.key_points && termsData.key_points.length > 0) {
                    const ul = document.createElement('ul');
                    ul.style.paddingLeft = '20px';
                    ul.style.marginTop = '5px';
                    termsData.key_points.forEach(point => {
                        const li = document.createElement('li');
                        li.textContent = point;
                        ul.appendChild(li);
                    });
                    keyPointsEl.appendChild(ul);
                }
            }
        });
    }

    loadDashboard();

    document.getElementById('btnExecute').addEventListener('click', () => {
        chrome.tabs.sendMessage(tab.id, { type: "EXECUTE_PENDING" }, (response) => {
            if (response) loadDashboard();
        });
    });

    // --- LOAD SETTINGS ---
    chrome.storage.local.get(['userPrefs', 'reviewMode', 'theme'], (result) => {
        // Apply theme first
        applyTheme(result.theme);

        const prefs = result.userPrefs || {};
        document.getElementById('pref_analytics').checked = prefs.analytics || false;
        document.getElementById('pref_marketing').checked = prefs.marketing || false;
        document.getElementById('pref_functional').checked = prefs.functional || false;
        document.getElementById('pref_datasale').checked = prefs.data_sale || false;
        
        document.getElementById('mode_review').checked = result.reviewMode || false;
    });

document.getElementById('mode_review').addEventListener('change', () => {
        const reviewMode = document.getElementById('mode_review').checked;
        chrome.storage.local.set({ reviewMode: reviewMode });
    });

    // SAVE SETTINGS
    document.getElementById('saveSettings').addEventListener('click', () => {
        const newPrefs = {
            analytics: document.getElementById('pref_analytics').checked,
            marketing: document.getElementById('pref_marketing').checked,
            functional: document.getElementById('pref_functional').checked,
            data_sale: document.getElementById('pref_datasale').checked
        };
        const reviewMode = document.getElementById('mode_review').checked;

        // Note: Theme is saved separately by its own event listener
        chrome.storage.local.set({ userPrefs: newPrefs, reviewMode: reviewMode }, () => {
            const msg = document.getElementById('saveMsg');
            msg.style.opacity = '1';
            setTimeout(() => msg.style.opacity = '0', 2000);
            chrome.storage.local.remove(hostname);
        });
    });
});