console.log("PrivacyLens: Active [Enhanced Agent Mode - Deep Scan & Optimized]");

// --- CONFIGURATION ---
const MAX_STEPS = 3;
const KNOWN_CMPS = [
    '#onetrust-banner-sdk', 
    '.onetrust-pc-dark-filter',
    '#truste-consent-track',
    '#usercentrics-root',
    '#cmp-box-container',
    '.fc-consent-root',
    '.trustarc-background',
    '#overlay-page',
    '#ibm-com.ibm-n.ibm-n--full-width' // IBM specific
];

// --- HELPER: Deep DOM Access (Shadow Root Support) ---
function deepQuerySelector(selector, root = document) {
    // 1. Try direct find
    let el = root.querySelector(selector);
    if (el) return el;

    // 2. Walk for Shadow Roots
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
    while (walker.nextNode()) {
        const node = walker.currentNode;
        if (node.shadowRoot) {
            const found = deepQuerySelector(selector, node.shadowRoot);
            if (found) return found;
        }
    }
    return null;
}

function getAllElementsDeep(root = document, collected = []) {
    // Collect from current scope
    const els = root.querySelectorAll('*');
    els.forEach(el => collected.push(el));

    // Traverse for Shadow Roots
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
    while (walker.nextNode()) {
        const node = walker.currentNode;
        if (node.shadowRoot) {
            getAllElementsDeep(node.shadowRoot, collected);
        }
    }
    return collected;
}

// --- 1. DOM SANITIZER (OPTIMIZED) ---
function sanitizeDOM(element, depth = 0) {
    // Optimization: Reduce depth to avoid token overflow
    if (depth > 12) return null; 
    
    // Handle Shadow Root if present
    let childrenSource = element.children;
    if (element.shadowRoot) childrenSource = element.shadowRoot.children;

    const style = window.getComputedStyle(element);
    const isCmpHidden = (element.tagName === 'INPUT' || element.classList.contains('switch'));
    
    // Optimization: Stricter visibility check
    if (!isCmpHidden && (style.display === 'none' || style.visibility === 'hidden' || element.offsetHeight === 0)) {
        if (!element.id || (!element.id.includes('onetrust') && !element.id.includes('truste'))) return null;
    }
    
    // Optimization: Reduced allowed tags
    const allowedTags = ['DIV', 'BUTTON', 'A', 'SPAN', 'FORM', 'INPUT', 'LABEL', 'H1', 'H2', 'H3', 'P', 'IMG', 'IFRAME'];
    if (!allowedTags.includes(element.tagName)) return null;

    let attributes = {};
    let classes = [];

    // Extract Classes (Limited length)
    if (element.classList && element.classList.length > 0) {
        classes = Array.from(element.classList).slice(0, 5); // Optimization: Limit classes
        attributes.class = classes.join(' ');
    } else if (typeof element.className === 'string' && element.className.trim() !== '') {
        attributes.class = element.className;
        classes = element.className.split(/\s+/).slice(0, 5);
    }

    if (element.tagName === 'INPUT') {
        attributes.type = element.type || 'text';
        attributes.checked = element.checked ? "true" : "false"; 
        attributes.name = element.name || '';
    }
    if (element.tagName === 'A' && element.href) attributes.href = element.href;
    if (element.id) attributes.id = element.id;
    
    // Optimization: Only essential ARIA
    if (element.getAttribute('aria-label')) attributes.ariaLabel = element.getAttribute('aria-label');
    if (element.getAttribute('role')) attributes.role = element.getAttribute('role');

    // Optimization: Stringify safely
    for (let key in attributes) attributes[key] = String(attributes[key]);

    let text = element.innerText ? element.innerText.substring(0, 100).toLowerCase() : ""; // Optimization: Limit text
    
    const safeKeywords = [
        "accept", "reject", "decline", "manage", "options", "save", "confirm", 
        "necessary", "marketing", "analytics", "custom", "allow", "update", 
        "choice", "selected", "preferences", "partners"
    ];
    
    const isSafeText = safeKeywords.some(kw => text.includes(kw));
    const isInteractive = ['BUTTON', 'A', 'INPUT'].includes(element.tagName) || element.getAttribute('role') === 'button' || element.onclick;

    const node = {
        tag: element.tagName.toLowerCase(),
        id: element.id || null,
        classes: classes,
        attributes: attributes,
        text_preview: (isSafeText || isInteractive) ? element.innerText.trim().substring(0, 60) : null,
        children: []
    };

    // Recursion
    for (let child of childrenSource) {
        const sanitizedChild = sanitizeDOM(child, depth + 1);
        if (sanitizedChild) node.children.push(sanitizedChild);
    }
    
    // Optimization: Aggressive Pruning of empty containers
    if (node.children.length === 0 && !isSafeText && !isInteractive && !attributes.id) return null;
    
    // Optimization: Flatten single-child generic divs
    if (node.tag === 'div' && node.children.length === 1 && !isInteractive && !attributes.id && (!node.classes || node.classes.length === 0)) {
        return node.children[0];
    }

    return node;
}

// --- 2. BANNER FINDER (Deep) ---
function findBannerCandidate() {
    for (let selector of KNOWN_CMPS) {
        const el = deepQuerySelector(selector);
        if (el) {
            console.log(`PrivacyLens: Found Known CMP -> ${selector}`);
            return el;
        }
    }

    const allElements = getAllElementsDeep(document);
    let bestCandidate = null;
    let maxScore = 0;

    allElements.forEach(el => {
        if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.tagName === 'META') return;
        if (!el.innerText || el.innerText.length < 30) return;
        if (el.offsetHeight > window.innerHeight * 0.9) return;

        let score = 0;
        const lowerText = el.innerText.toLowerCase();
        const lowerId = (el.id || "").toLowerCase();
        const lowerClass = (typeof el.className === 'string' ? el.className : "").toLowerCase();

        if (lowerText.includes("cookie") || lowerText.includes("privacy") || lowerText.includes("consent")) score += 10;
        if (lowerText.includes("accept") && lowerText.includes("reject")) score += 20;
        if (lowerText.includes("manage") || lowerText.includes("preferences")) score += 10;
        
        if (lowerId.includes("cookie") || lowerId.includes("banner") || lowerId.includes("consent")) score += 15;
        if (lowerClass.includes("cookie") || lowerClass.includes("modal") || lowerClass.includes("popup")) score += 10;
        
        const style = window.getComputedStyle(el);
        const zIndex = parseInt(style.zIndex);
        if (!isNaN(zIndex) && zIndex > 500) score += 15;
        
        if (style.position === 'fixed' || style.position === 'sticky') score += 15;
        
        if (score > maxScore) {
            maxScore = score;
            bestCandidate = el;
        }
    });

    if (maxScore > 25) return bestCandidate;
    return null;
}

// --- 3. EXECUTOR ---
function simulateClick(element) {
    if (!element) return false;
    
    if (element.tagName === 'A' && element.href) {
        const url = element.href.toLowerCase();
        const text = element.innerText.toLowerCase();
        const isSafeLink = url.startsWith('javascript:') || url.includes('#') || url === window.location.href;
        const isSettingsLink = text.includes("manage") || text.includes("setting") || text.includes("prefer") || text.includes("option");
        const isPolicyLink = text.includes("policy") || text.includes("statement") || text.includes("notice");

        if (!isSafeLink && !isSettingsLink && isPolicyLink) {
            console.warn("PrivacyLens: BLOCKED unsafe navigation to:", url);
            showToast("⚠️ PrivacyLens blocked a redirect to Policy Page", "warning");
            return false;
        }
    }

    if (element.disabled || typeof element.click !== 'function') return false;
    for (const type of ['mouseover', 'mousedown', 'mouseup']) {
        element.dispatchEvent(new MouseEvent(type, { view: window, bubbles: true, cancelable: true, buttons: 1 }));
    }
    if (element.tagName === 'A' && element.href?.toLowerCase().startsWith('javascript:')) return false;
    element.click();
    return true;
}

async function executeRule(rule) {
    if (!rule?.outcome || ["ERROR", "UNKNOWN"].includes(rule.outcome)) return false;
    
    console.log(`PrivacyLens: Action -> ${rule.outcome}`);
    let actionLog = [];

    if (!Array.isArray(rule.actions) || !rule.actions.length) return false;

    for (let action of rule.actions) {
        await new Promise(r => setTimeout(r, 800)); 
        
        let target = null;
        if (action.selector) {
            try { target = deepQuerySelector(action.selector); } catch(e){}
        }

        if (!target && action.target_text) {
            if (action.target_text.length > 50) return false;
            const allEls = getAllElementsDeep(document);
            const cleanTarget = action.target_text.toLowerCase().replace(/[.,/#!$%^&*;:{}=\-_`~()]/g,"").trim();
            
            target = allEls.find(el => {
                if (!['BUTTON', 'A', 'INPUT', 'LABEL', 'SPAN', 'DIV'].includes(el.tagName)) return false;
                const txt = el.innerText ? el.innerText.toLowerCase().replace(/[.,/#!$%^&*;:{}=\-_`~()]/g,"").trim() : "";
                if (txt.length === 0) return false;
                if (txt === cleanTarget) return true;
                if (cleanTarget.length > 3 && txt.length > 3) return txt.includes(cleanTarget) || cleanTarget.includes(txt);
                return false;
            });
        }

        if (!target || target.disabled) return false;

        const originalBorder = target.style.border;
        target.style.border = "3px solid #00D2FF";
        setTimeout(() => target.style.border = originalBorder, 1000);
        
        if (action.type === 'toggle_on' || action.type === 'toggle_off') {
            const desired = action.type === 'toggle_on';
            const input = target.control || target.querySelector?.('input[type="checkbox"]') || target;
            const read = () => {
                if (input.type === 'checkbox') return input.checked;
                const value = input.getAttribute('aria-checked');
                return value === 'true' ? true : value === 'false' ? false : null;
            };
            // Do not invert a matching switch or guess the state of an opaque control.
            if (read() === null || input.disabled) return false;
            if (read() !== desired) {
                if (!simulateClick(input)) return false;
                await new Promise(resolve => setTimeout(resolve, 250));
                if (!input.isConnected || read() !== desired) return false;
            }
            actionLog.push(`Switch ${desired ? 'on' : 'off'}: ${action.target_text || action.selector}`);
        } else {
            if (!simulateClick(target)) return false;
            actionLog.push(`Clicked: ${action.target_text || action.selector}`);
        }
    }
    return actionLog;
}

async function applyAndRecord(rule, prefs) {
    let log;
    try {
        log = await executeRule(rule);
    } catch (error) {
        console.warn('Could not execute consent rule', error);
    }
    const status = !log ? 'blocked' : rule.outcome === 'OPEN_OPTIONS' ? 'options_opened' : 'unverified';
    const record = {
        status, outcome: rule.outcome, timestamp: Date.now(), actionLog: log || [],
        summary: log ? 'Check the saved choices on this site.' : 'Could not safely complete the requested actions.'
    };
    if (status === 'unverified' && ['CUSTOMIZED', 'REJECT_ALL'].includes(rule.outcome)) {
        record.feedback = { url: window.location.hostname, rule, user_preferences: prefs };
    }
    await chrome.storage.local.set({ [window.location.hostname]: record });
    return status;
}

// --- 4. MAIN AGENT LOOP ---
async function runAgent(step = 1) {
    if (step === 1 && hasExecuted) return;
    if (step > MAX_STEPS) return;

    analysisRunning = true;
    console.log(`PrivacyLens: Scanning (Step ${step})...`);
    await new Promise(r => setTimeout(r, 1500)); 

    const banner = findBannerCandidate();
    if (!banner) {
        if (step === 1 && !window.hasRetried) {
            window.hasRetried = true;
            setTimeout(() => runAgent(1), 2000);
        }
        analysisRunning = false;
        return;
    }

    const sanitizedTree = sanitizeDOM(banner);
    if (!sanitizedTree) {
        analysisRunning = false;
        return;
    }

    chrome.storage.local.get(['userPrefs', 'reviewMode'], (result) => {
        const prefs = result.userPrefs || { analytics: false, marketing: false };
        const isReviewMode = result.reviewMode || false;

        chrome.runtime.sendMessage({
            type: "ANALYZE_DOM",
            payload: { url: window.location.hostname, dom_structure: sanitizedTree, user_preferences: prefs }
        }, async (response) => {
            if (chrome.runtime.lastError || !response || !response.success) {
                analysisRunning = false;
                return;
            }

            const rule = response.rule;
            console.log(`PrivacyLens: Rule received (${rule.outcome})`);
            
            if (isReviewMode && step === 1) {
                chrome.storage.local.set({ 
                    [window.location.hostname]: { status: "pending_review", outcome: "WAITING", summary: rule.summary, pendingRule: rule, pendingPrefs: prefs }
                });
                hasExecuted = true;
                analysisRunning = false;
                return;
            }

            const status = await applyAndRecord(rule, prefs);
            hasExecuted = true;
            analysisRunning = false;
            if (status === 'options_opened' && step < MAX_STEPS) {
                setTimeout(() => runAgent(step + 1), 2500);
            } else {
                showToast(status === 'blocked' ? 'PrivacyLens: Action blocked.' :
                    'PrivacyLens: Check your saved cookie settings.', 'warning');
            }
        });
    });
}

// --- 5. PRIVACY POLICY SCANNER ---
async function scanAndAnalyzePolicy() {
    const allEls = getAllElementsDeep(document);
    const policyKeywords = /privacy policy|privacy notice|cookie policy|data policy|legal notice/i;
    const policyLink = allEls.find(el => 
        el.tagName === 'A' && el.href && (
            policyKeywords.test(el.innerText) || 
            policyKeywords.test(el.textContent) || 
            (el.ariaLabel && policyKeywords.test(el.ariaLabel)) ||
            (el.title && policyKeywords.test(el.title))
        )
    );
    
    if (policyLink && policyLink.href) {
        console.log(`PrivacyLens: Found Policy at ${policyLink.href}`);
        chrome.runtime.sendMessage({ type: "FETCH_URL", url: policyLink.href }, (response) => {
            if (response && response.success) {
                chrome.runtime.sendMessage({
                    type: "ANALYZE_POLICY",
                    payload: { url: policyLink.href, text: response.text }
                }, (analysisRes) => {
                    if (analysisRes && analysisRes.success) {
                        chrome.storage.local.set({ [window.location.hostname + "_policy"]: analysisRes.analysis });
                    }
                });
            }
        });
    }
}

async function scanAndAnalyzeTerms() {
    const allEls = getAllElementsDeep(document);
    const termsKeywords = /terms and conditions|terms of service|terms of use|legal terms|user agreement|terms|usage policy|service agreement/i;
    
    const termsLink = allEls.find(el => {
        const hasLink = el.href || el.dataset.href || el.getAttribute('role') === 'link';
        if (!hasLink) return false;

        const textContent = (el.innerText || el.textContent || el.ariaLabel || el.title || '').trim();
        if (termsKeywords.test(textContent)) return true;

        // Check for keywords in any descendant node
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false);
        let node;
        while (node = walker.nextNode()) {
            if (termsKeywords.test(node.nodeValue)) return true;
        }

        return false;
    });
    
    const href = termsLink ? (termsLink.href || termsLink.dataset.href) : null;

    if (href) {
        console.log(`PrivacyLens: Found Terms at ${href}`);
        chrome.runtime.sendMessage({ type: "FETCH_URL", url: href }, (response) => {
            if (response && response.success) {
                chrome.runtime.sendMessage({
                    type: "ANALYZE_TERMS",
                    payload: { url: href, text: response.text }
                }, (analysisRes) => {
                    if (analysisRes && analysisRes.success) {
                        chrome.storage.local.set({ [window.location.hostname + "_terms"]: analysisRes.analysis });
                    }
                });
            }
        });
    }
}

// --- UI UTILS ---
function showToast(message, type="info") {
    // Simple toast implementation to avoid dependency issues if not present
    const toast = document.createElement("div");
    toast.innerText = message;
    toast.style.position = "fixed";
    toast.style.bottom = "20px";
    toast.style.right = "20px";
    toast.style.backgroundColor = type === "success" ? "#4CAF50" : "#333";
    toast.style.color = "#fff";
    toast.style.padding = "10px 20px";
    toast.style.borderRadius = "5px";
    toast.style.zIndex = "10000";
    toast.style.boxShadow = "0 2px 5px rgba(0,0,0,0.2)";
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

// --- INITIALIZATION ---
let analysisRunning = false;
let hasExecuted = false;
let hasScannedLegalDocs = false; // New flag

function init() {
    console.log("PrivacyLens: Initializing Deep Observer...");

    chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
        if (request.type === "EXECUTE_PENDING") {
            const hostname = window.location.hostname;
            chrome.storage.local.get(hostname, async (data) => {
                const siteData = data[hostname];
                if (siteData && siteData.status === "pending_review" && siteData.pendingRule) {
                    const status = await applyAndRecord(siteData.pendingRule, siteData.pendingPrefs || {});
                    sendResponse({ success: status !== 'blocked' });
                } else {
                    sendResponse({ success: false });
                }
            });
            return true; // Keep the message channel open for async response
        }
    });
    
    // Scan for legal documents once
    if (!hasScannedLegalDocs) {
        scanAndAnalyzePolicy();
        scanAndAnalyzeTerms();
        hasScannedLegalDocs = true;
    }

    // Run agent for cookie banner interaction
    setTimeout(() => { runAgent(1); }, 1500);

    const observer = new MutationObserver((mutations) => {
        if (hasExecuted || analysisRunning) return;
        let shouldScan = false;
        for (let mutation of mutations) {
            if (mutation.addedNodes.length > 0) { shouldScan = true; break; }
        }
        if (shouldScan) {
            if (window.privacyLensTimeout) clearTimeout(window.privacyLensTimeout);
            window.privacyLensTimeout = setTimeout(() => runAgent(1), 1000);
        }
    });
    observer.observe(document.body, { childList: true, subtree: true });
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
