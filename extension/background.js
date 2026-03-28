chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.type === "ANALYZE_DOM") {
        fetch("http://127.0.0.1:8000/synthesize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request.payload)
        })
        .then(response => response.json())
        .then(data => sendResponse({ success: true, rule: data }))
        .catch(error => {
            console.error("PrivacyLens Backend Error:", error);
            sendResponse({ success: false, error: error.message });
        });
        return true; 
    }

    if (request.type === "ANALYZE_POLICY") {
        fetch("http://127.0.0.1:8000/analyze_policy", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request.payload)
        })
        .then(response => response.json())
        .then(data => sendResponse({ success: true, analysis: data }))
        .catch(error => {
            sendResponse({ success: false, error: error.message });
        });
        return true;
    }

    if (request.type === "ANALYZE_TERMS") {
        fetch("http://127.0.0.1:8000/analyze_terms", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request.payload)
        })
        .then(response => response.json())
        .then(data => sendResponse({ success: true, analysis: data }))
        .catch(error => {
            sendResponse({ success: false, error: error.message });
        });
        return true;
    }

    if (request.type === "FETCH_URL") {
        fetch(request.url)
            .then(res => res.text())
            .then(text => sendResponse({ success: true, text: text }))
            .catch(err => sendResponse({ success: false, error: err.message }));
        return true;
    }

    if (request.type === "SEND_FEEDBACK") {
        fetch("http://127.0.0.1:8000/feedback", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request.payload)
        })
        .then(response => response.json())
        .then(data => sendResponse({ success: true }))
        .catch(error => console.error("Feedback Error:", error));
        return true;
    }
});