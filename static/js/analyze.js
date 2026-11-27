/*
 * analyze.js - logic of the Analyze page (/).
 *
 * - "Load a ... example" buttons fill the form with a random demo email
 * - "Analyze" sends the form to /api/analyze and shows the result panel
 */

"use strict";

const MAX_BODY = 20000;

const form = document.getElementById("analyze-form");
const senderInput = document.getElementById("sender");
const subjectInput = document.getElementById("subject");
const bodyInput = document.getElementById("body");
const analyzeBtn = document.getElementById("analyze-btn");
const formError = document.getElementById("form-error");
const charCount = document.getElementById("char-count");
const exampleInfo = document.getElementById("example-info");
const resultPanel = document.getElementById("result");

/** Show or hide the error message under the form. */
function showError(message) {
  formError.textContent = message || "";
  formError.hidden = !message;
}

/** Update the "n / 20,000 characters" counter. */
function updateCount() {
  const n = bodyInput.value.length;
  charCount.textContent = `${n.toLocaleString("en-US")} / ${MAX_BODY.toLocaleString("en-US")} characters`;
  charCount.classList.toggle("over", n > MAX_BODY);
}

/** Fill the form with a random demo email of the given true label. */
async function loadExample(label) {
  showError("");
  try {
    const emails = (await fetchDemoInbox()).filter((e) => e.true_label === label);
    const email = emails[Math.floor(Math.random() * emails.length)];
    senderInput.value = email.sender;
    subjectInput.value = email.subject;
    bodyInput.value = email.body;
    exampleInfo.textContent = `Loaded demo email #${email.id} (${email.source}, true label: ${email.true_label}).`;
    exampleInfo.hidden = false;
    updateCount();
  } catch (err) {
    showError(err.message);
  }
}

/** Send the form to the firewall and display the result. */
async function onSubmit(event) {
  event.preventDefault();
  showError("");

  // Same checks as the server, to give instant feedback.
  if (!bodyInput.value.trim()) return showError("Please enter the email body.");
  if (bodyInput.value.length > MAX_BODY) return showError("The body is longer than 20,000 characters.");

  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Analyzing...";
  resultPanel.innerHTML = `<div class="placeholder"><span class="spinner big"></span><p>Analyzing...</p></div>`;

  try {
    const result = await analyzeEmail({
      sender: senderInput.value,
      subject: subjectInput.value,
      body: bodyInput.value,
    });
    resultPanel.innerHTML = renderResult(result);
  } catch (err) {
    resultPanel.innerHTML = `<div class="placeholder"><p>No result.</p></div>`;
    showError(err.message);
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = "Analyze";
  }
}

form.addEventListener("submit", onSubmit);
bodyInput.addEventListener("input", updateCount);
document.getElementById("load-phishing").addEventListener("click", () => loadExample("Phishing"));
document.getElementById("load-legit").addEventListener("click", () => loadExample("Legitimate"));
updateCount();
