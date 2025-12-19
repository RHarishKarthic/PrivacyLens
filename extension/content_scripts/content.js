chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "get_data") {
        const pageText = document.body.innerText.substring(0, 6000);
        const pageUrl = window.location.href;

        fetch("http://127.0.0.1:8000/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: pageText, url: pageUrl })
        })
        .then(res => res.json())
        .then(data => sendResponse({ status: "success", analysis: data }))
        .catch(err => sendResponse({ status: "error", message: err.message }));

        return true; 
    }
});