async function analyze() {
    const text = document.getElementById("text").value;
    const resultEl = document.getElementById("result");
    const buttonEl = document.querySelector("button");

    if (!text.trim()) {
        resultEl.className = "result result-warning";
        resultEl.innerHTML = "Please enter some text to analyze.";
        return;
    }

    resultEl.className = "result result-loading";
    resultEl.innerHTML = "Analyzing text...";
    if (buttonEl) {
        buttonEl.disabled = true;
    }

    try {
        const res = await fetch("/analyze", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ text })
        });

        const data = await res.json();
        const analyses = Array.isArray(data.llm_model_analyses) ? data.llm_model_analyses : [];
        const analysisCards = analyses
            .map((entry) => {
                if (entry.parsed) {
                    return `
                        <div class="card">
                            <h3>${entry.model}</h3>
                            <p><strong>Label:</strong> ${entry.parsed.label}</p>
                            <p><strong>Confidence:</strong> ${entry.parsed.confidence}%</p>
                            <p><strong>Reason:</strong> ${entry.parsed.reason}</p>
                        </div>
                    `;
                }

                return `
                    <div class="card">
                        <h3>${entry.model || "Ollama Model"}</h3>
                        <pre>${entry.error || entry.content || "No response"}</pre>
                    </div>
                `;
            })
            .join("");

        const llmBlock = analyses.length
            ? `
                <div class="card">
                    <h3>Local Model Votes</h3>
                    <p><strong>Average AI Confidence:</strong> ${data.features.llm_ai_confidence ?? "n/a"}%</p>
                </div>
                ${analysisCards}
            `
            : data.llm_analysis_parsed && data.llm_analysis_parsed.label
            ? `
                <div class="card">
                    <h3>Ollama Verdict</h3>
                    <p><strong>Label:</strong> ${data.llm_analysis_parsed.label}</p>
                    <p><strong>Confidence:</strong> ${data.llm_analysis_parsed.confidence}%</p>
                    <p><strong>Reason:</strong> ${data.llm_analysis_parsed.reason}</p>
                </div>
            `
            : data.llm_analysis
                ? `
                    <div class="card">
                        <h3>Ollama Status</h3>
                        <pre>${data.llm_analysis}</pre>
                    </div>
                `
                : "";

        const disagreement = analyses.some((entry) => entry.parsed && entry.parsed.label !== data.label)
            || (data.llm_analysis_parsed && data.llm_analysis_parsed.label && data.llm_analysis_parsed.label !== data.label)
            ? `<p class="warning">The final verdict blends heuristics with Ollama, so the two signals disagreed on this sample.</p>`
            : "";

        resultEl.className = data.label === "AI" ? "result result-ai" : "result result-human";

        resultEl.innerHTML = `
            <div class="card">
                <h3>Final Verdict</h3>
                <p><strong>Label:</strong> ${data.label}</p>
                <p><strong>Confidence:</strong> ${data.confidence}%</p>
                ${disagreement}
            </div>
            <div class="card">
                <h3>Heuristic Signal</h3>
                <p><strong>Heuristic AI Confidence:</strong> ${data.features.heuristic_ai_confidence}%</p>
                <p><strong>Base Score:</strong> ${data.features.base_score}</p>
                <pre>${JSON.stringify(data.features, null, 2)}</pre>
            </div>
            ${llmBlock}
        `;
    } catch (error) {
        resultEl.className = "result result-warning";
        resultEl.innerHTML = `Analysis failed: ${error.message}`;
    } finally {
        if (buttonEl) {
            buttonEl.disabled = false;
        }
    }
}
