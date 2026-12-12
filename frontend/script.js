
const API_URL = "http://127.0.0.1:8000";

let claims = [];
let selectedClaimId = "";
let chatMessages = [];

const $ = (id) => document.getElementById(id);

function showLoading(message = "Processing your request...") {
    const element = $("loadingMessage");
    if (element) {
        element.textContent = message;
        element.style.display = "block";
    }
}

function hideLoading() {
    const element = $("loadingMessage");
    if (element) {
        element.textContent = "";
        element.style.display = "none";
    }
}

function showError(message) {
    const element = $("errorMessage");
    if (element) {
        element.textContent = message;
        element.style.display = "block";
    }
}

function clearError() {
    const element = $("errorMessage");
    if (element) {
        element.textContent = "";
        element.style.display = "none";
    }
}

function showResult(elementId, value) {
    const element = $(elementId);
    if (element) {
        element.textContent = typeof value === "string"
            ? value
            : JSON.stringify(value, null, 2);
    }
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

async function apiRequest(path, options = {}) {
    const response = await fetch(`${API_URL}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.detail || data.message || `Request failed (${response.status})`
        );
    }

    return data;
}

function formatCurrency(value) {
    const amount = Number(value);

    if (!Number.isFinite(amount)) {
        return "Amount unavailable";
    }

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    }).format(amount);
}

function getMissingDocuments(claim) {
    const required = claim.required_documents || [];
    const submitted = claim.documents_submitted || [];

    return required.filter(document => !submitted.includes(document));
}

function parseIncidentDate(value) {
    if (!value) return null;

    const date = new Date(value);

    return Number.isNaN(date.getTime()) ? null : date;
}

function detectClaimConflict(claim) {
    const description = (
        (claim.incident_description || "") + " " +
        (claim.additional_notes || "")
    ).toLowerCase();

    const damagePairs = [
        ["front bumper", "rear bumper"],
        ["front side", "rear side"],
        ["left side", "right side"],
        ["front door", "rear door"],
        ["left door", "right door"]
    ];

    const damageConflict = damagePairs.some(
        pair => description.includes(pair[0]) &&
                description.includes(pair[1])
    );

    const conflictKeywords = [
        "conflicting date",
        "date conflict",
        "different incident date",
        "inconsistent date",
        "conflicting damage",
        "damage description conflict",
        "inconsistent information",
        "contradictory information"
    ];

    const keywordConflict = conflictKeywords.some(
        keyword => description.includes(keyword)
    );

    const incidentDates = [];

    const originalDate = parseIncidentDate(claim.incident_date);

    if (originalDate) {
        incidentDates.push(
            `${originalDate.getMonth()}-${originalDate.getDate()}`
        );
    }

    const monthPattern =
        /\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}(?:,?\s+\d{4})?\b/gi;

    const noteDates = description.match(monthPattern) || [];

    noteDates.forEach(value => {
        const date = new Date(value);

        if (!Number.isNaN(date.getTime())) {
            incidentDates.push(
                `${date.getMonth()}-${date.getDate()}`
            );
        }
    });

    const garageDate = parseIncidentDate(claim.garage_incident_date);

    if (garageDate) {
        incidentDates.push(
            `${garageDate.getMonth()}-${garageDate.getDate()}`
        );
    }

    const dateConflict = new Set(incidentDates).size > 1;

    return damageConflict || keywordConflict || dateConflict;
}

function calculateRisk(claim) {
    const missingDocuments = getMissingDocuments(claim);

    let riskScore = missingDocuments.length;

    const previousClaims = Number(
        claim.previous_claim_count ?? claim.previous_claims ?? 0
    );

    if (previousClaims >= 3) {
        riskScore += 2;
    } else if (previousClaims >= 2) {
        riskScore += 1;
    }

    const incidentDate = parseIncidentDate(claim.incident_date);
    const policyStart = parseIncidentDate(claim.policy_valid_from);
    const policyEnd = parseIncidentDate(claim.policy_valid_to);

    const policyValid = Boolean(
        incidentDate &&
        policyStart &&
        policyEnd &&
        policyStart <= incidentDate &&
        incidentDate <= policyEnd
    );

    if (!policyValid) {
        riskScore += 2;
    }

    if (detectClaimConflict(claim)) {
        riskScore += 2;
    }

    if (riskScore >= 5) return "High";
    if (riskScore >= 2) return "Medium";

    return "Low";
}

function updateDashboard() {
    const total = claims.length;

    const pending = claims.filter(
        claim => claim.investigation_status === "Pending"
    ).length;

    const highRisk = claims.filter(
        claim => calculateRisk(claim) === "High"
    ).length;

    const missingDocuments = claims.filter(
        claim => getMissingDocuments(claim).length > 0
    ).length;

    if ($("totalClaims")) $("totalClaims").textContent = total;
    if ($("pendingClaims")) $("pendingClaims").textContent = pending;
    if ($("highRiskClaims")) $("highRiskClaims").textContent = highRisk;
    if ($("missingDocuments")) {
        $("missingDocuments").textContent = missingDocuments;
    }
}

function renderClaims() {
    const table = $("claimsTable");

    if (!table) return;

    table.innerHTML = "";

    claims.forEach(claim => {
        const row = document.createElement("tr");

        row.innerHTML = `
            <td>${escapeHTML(claim.claim_id)}</td>
            <td>${escapeHTML(claim.customer)}</td>
            <td>${escapeHTML(claim.policy_type)}</td>
            <td>${escapeHTML(formatCurrency(claim.claim_amount))}</td>
            <td>${escapeHTML(claim.investigation_status)}</td>
            <td>
                <button type="button"
                    class="select-claim-button"
                    data-claim-id="${escapeHTML(claim.claim_id)}">
                    Select
                </button>
            </td>
        `;

        table.appendChild(row);
    });

    table.onclick = event => {
        const button = event.target.closest("[data-claim-id]");

        if (button) {
            selectClaim(button.dataset.claimId);
        }
    };
}

function renderClaimSelector() {
    const selector = $("selectedClaim");

    if (!selector) return;

    const previousValue = selectedClaimId;

    selector.innerHTML = '<option value="">Select a claim</option>';

    claims.forEach(claim => {
        const option = document.createElement("option");

        option.value = claim.claim_id;
        option.textContent =
            `${claim.claim_id} - ${claim.customer}`;

        selector.appendChild(option);
    });

    if (claims.some(claim => claim.claim_id === previousValue)) {
        selector.value = previousValue;
    } else {
        selectedClaimId = "";
    }
}

async function checkAPI() {
    const statusElement = $("apiStatus");

    try {
        const result = await apiRequest("/health");

        if (statusElement) {
            statusElement.textContent =
                result.status === "healthy"
                    ? "API Connected"
                    : "API Status Unknown";
        }

        await loadClaims();
    } catch (error) {
        if (statusElement) {
            statusElement.textContent = "API Unavailable";
        }

        showError(
            "Cannot connect to ClaimSense API. Make sure the backend server is running."
        );
    }
}

async function loadClaims() {
    clearError();

    try {
        const result = await apiRequest("/claims");

        claims = Array.isArray(result)
            ? result
            : result.claims || [];

        updateDashboard();
        renderClaims();
        renderClaimSelector();

    } catch (error) {
        showError(`Unable to load claims: ${error.message}`);
    }
}

function selectClaim(claimId) {
    selectedClaimId = claimId;

    if ($("selectedClaim")) {
        $("selectedClaim").value = claimId;
    }

    const claim = claims.find(
        item => item.claim_id === claimId
    );

    if (claim) {
        showResult("analysisResult", {
            claim_id: claim.claim_id,
            customer: claim.customer,
            status: claim.investigation_status,
            claim_amount: formatCurrency(claim.claim_amount),
            risk_level: calculateRisk(claim),
            missing_documents: getMissingDocuments(claim)
        });
    }

    clearError();
}

async function submitClaim(event) {
    event.preventDefault();
    clearError();

    const form = $("claimForm");

    if (!form) return;

    const documents = Array.from(
        form.querySelectorAll(
            'input[name="documents_submitted"]:checked'
        )
    ).map(input => input.value);

    const claimData = {
        customer: $("customer").value.trim(),
        policy_number: $("policy_number").value.trim(),
        policy_type: $("policy_type").value,
        policy_valid_from: $("policy_valid_from").value,
        policy_valid_to: $("policy_valid_to").value,
        incident_date: $("incident_date").value,
        vehicle_type: $("vehicle_type").value.trim(),
        vehicle_age: Number($("vehicle_age").value),
        claim_amount: Number($("claim_amount").value),
        repair_estimate: Number($("repair_estimate").value),
        incident_description: $("incident_description").value.trim(),
        additional_notes: $("additional_notes").value.trim(),
        documents_submitted: documents
    };

    try {
        showLoading("Submitting your claim...");

        const result = await apiRequest("/claims", {
            method: "POST",
            body: JSON.stringify(claimData)
        });

        showResult("submissionResult", {
            message: result.message,
            claim: result.claim
        });

        form.reset();

        await loadClaims();

        if (result.claim?.claim_id) {
            selectClaim(result.claim.claim_id);
        }

    } catch (error) {
        showError(`Claim submission failed: ${error.message}`);
        showResult("submissionResult", error.message);
    } finally {
        hideLoading();
    }
}

async function analyseSelectedClaim() {
    clearError();

    if (!selectedClaimId) {
        showError("Please select a claim first.");
        return;
    }

    try {
        showLoading("AI is analysing the selected claim...");

        const result = await apiRequest(
            `/claims/${encodeURIComponent(selectedClaimId)}/analyse`,
            { method: "POST" }
        );

        if (result.status === "invalid_response") {
            throw new Error(
                `Invalid AI response: ${result.message || "The AI returned an invalid result."}`
            );
        }

        if (result.status !== "success" || !result.ai_analysis) {
            throw new Error(
                result.message || "The AI analysis could not be completed."
            );
        }

        const analysis = result.ai_analysis;

        showResult("analysisResult", {
            claim_id: analysis.claim_id,
            classification: analysis.claim_type,
            risk_level: analysis.risk_level,
            missing_information: analysis.missing_information,
            recommended_action: analysis.recommended_action,
            confidence: analysis.confidence,
            claim_summary: analysis.claim_summary,
            coverage_explanation: analysis.coverage_explanation,
            policy_references: analysis.policy_references
        });

        if ($("recommendation")) {
            $("recommendation").textContent =
                analysis.recommended_action || "No recommendation available.";
        }

        if ($("supportingEvidence")) {
            $("supportingEvidence").textContent = JSON.stringify({
                claim_summary: analysis.claim_summary,
                coverage_explanation: analysis.coverage_explanation,
                policy_references: analysis.policy_references,
                missing_information: analysis.missing_information
            }, null, 2);
        }

        if (!analysis.policy_references?.length) {
            showError("No relevant policy information was found for this claim.");
        }

    } catch (error) {
        showResult("analysisResult", error.message);
        showError(error.message);
    } finally {
        hideLoading();
    }
}

async function investigateSelectedClaim() {
    clearError();

    if (!selectedClaimId) {
        showError("Please select a claim first.");
        return;
    }

    try {
        showLoading("Running the claim investigation agent...");

        const result = await apiRequest(
            `/claims/${encodeURIComponent(selectedClaimId)}/investigate`,
            { method: "POST" }
        );

        showResult("analysisResult", result);

        if (result.status === "error") {
            showError(result.message || "Investigation failed.");
        }

    } catch (error) {
        showError(`Investigation failed: ${error.message}`);
    } finally {
        hideLoading();
    }
}

function addChatMessage(role, message) {
    const history = $("chatHistory");

    chatMessages.push({ role, message });

    if (!history) return;

    const messageElement = document.createElement("div");
    messageElement.className = `chat-message ${role}`;
    messageElement.textContent = message;

    history.appendChild(messageElement);
    history.scrollTop = history.scrollHeight;
}

async function sendMessage() {
    clearError();

    const input = $("chatMessage");
    const message = input?.value.trim();

    if (!selectedClaimId) {
        showError("Select a claim before using the investigator chatbot.");
        return;
    }

    if (!message) {
        showError("Please enter a message.");
        return;
    }

    addChatMessage("user", message);
    input.value = "";

    try {
        showLoading("Investigator assistant is preparing a response...");

        const result = await apiRequest("/chat", {
            method: "POST",
            body: JSON.stringify({
                claim_id: selectedClaimId,
                message: message
            })
        });

        if (result.status !== "success") {
            throw new Error(
                result.message || "The chatbot could not process your request."
            );
        }

        let responseText = result.answer || "No answer was returned.";

        if (result.tool_name) {
            responseText +=
                `\n\nTool used: ${result.tool_name}`;

            if (result.tool_result !== undefined) {
                responseText +=
                    `\nTool result:\n${JSON.stringify(result.tool_result, null, 2)}`;
            }
        }

        addChatMessage("assistant", responseText);

    } catch (error) {
        addChatMessage("assistant", `Error: ${error.message}`);
        showError(error.message);
    } finally {
        hideLoading();
    }
}

async function updateClaimStatus() {
    clearError();

    if (!selectedClaimId) {
        showError("Please select a claim first.");
        return;
    }

    const newStatus = $("newStatus")?.value;
    const humanApproval = $("humanApproval");

    if (!newStatus) {
        showError("Please select a status.");
        return;
    }

    if (!humanApproval?.checked) {
        showError("Please confirm that you have reviewed this decision.");
        return;
    }

    const confirmed = window.confirm(
        `Are you sure you want to change ${selectedClaimId} to "${newStatus}"?`
    );

    if (!confirmed) return;

    try {
        showLoading("Updating claim status...");

        const result = await apiRequest(
            `/claims/${encodeURIComponent(selectedClaimId)}/status`,
            {
                method: "POST",
                body: JSON.stringify({
                    new_status: newStatus,
                    human_confirmed: true
                })
            }
        );

        showResult("approvalResult", result);

        if (result.status === "success") {
            humanApproval.checked = false;
            await loadClaims();
        } else {
            showError(result.message || "The claim status was not updated.");
        }

    } catch (error) {
        showError(`Status update failed: ${error.message}`);
        showResult("approvalResult", error.message);
    } finally {
        hideLoading();
    }
}

window.checkAPI = checkAPI;
window.loadClaims = loadClaims;
window.selectClaim = selectClaim;
window.submitClaim = submitClaim;
window.analyseSelectedClaim = analyseSelectedClaim;
window.investigateSelectedClaim = investigateSelectedClaim;
window.sendMessage = sendMessage;
window.updateClaimStatus = updateClaimStatus;

document.addEventListener("DOMContentLoaded", () => {
    if ($("selectedClaim")) {
        $("selectedClaim").addEventListener("change", event => {
            selectClaim(event.target.value);
        });
    }

    checkAPI();
});
