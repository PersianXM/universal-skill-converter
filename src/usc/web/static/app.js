(() => {
  const form = document.getElementById("convert-form");
  const content = document.getElementById("content");
  const fileInput = document.getElementById("file");
  const dropzone = document.getElementById("dropzone");
  const dropLabel = document.getElementById("drop-label");
  const convertBtn = document.getElementById("convert-btn");
  const analyzeBtn = document.getElementById("analyze-btn");
  const errorEl = document.getElementById("form-error");
  const result = document.getElementById("result");
  const resultTitle = document.getElementById("result-title");
  const resultBody = document.getElementById("result-body");
  const downloadBtn = document.getElementById("download-btn");

  let lastBlob = null;
  let lastName = "skill.zip";

  function showError(msg) {
    errorEl.hidden = !msg;
    errorEl.textContent = msg || "";
  }

  function setBusy(busy, label) {
    convertBtn.disabled = busy;
    analyzeBtn.disabled = busy;
    if (busy && label === "Analyzing…") {
      analyzeBtn.textContent = label;
      convertBtn.textContent = "Convert";
    } else {
      convertBtn.textContent = busy && label ? label : "Convert";
      analyzeBtn.textContent = "Analyze only";
    }
  }

  function updateDropLabel() {
    const f = fileInput.files && fileInput.files[0];
    if (f) {
      dropzone.classList.add("has-file");
      dropLabel.textContent = f.name;
    } else {
      dropzone.classList.remove("has-file");
      dropLabel.textContent = "Drop zip / .md — or click to browse";
    }
  }

  function buildFormData() {
    const fd = new FormData(form);
    if (!fileInput.files || !fileInput.files[0]) {
      fd.delete("file");
    }
    if (!fd.get("optimize_flag")) {
      fd.set("optimize_flag", "false");
    }
    return fd;
  }

  function formatReport(report) {
    const tests = Object.entries(report.tests || {})
      .map(([k, v]) => `  ${v ? "[OK]" : "[X]"} ${k}`)
      .join("\n");
    const warnings = (report.warnings || []).map((w) => `  - ${w}`).join("\n") || "  none";
    const security =
      (report.security || []).map((s) => `  [${s.severity}] ${s.message}`).join("\n") ||
      "  none";
    return [
      `Skill: ${report.skill}`,
      `Source: ${report.source} (${report.detection_confidence ?? "?"}%)`,
      `Target: ${report.target}`,
      `Compatibility: ${report.compatibility}%`,
      `Quality: ${report.quality}/100`,
      "",
      "Warnings:",
      warnings,
      "",
      "Tests:",
      tests,
      "",
      "Security:",
      security,
    ].join("\n");
  }

  function showResult(title, body, canDownload) {
    result.hidden = false;
    resultTitle.textContent = title;
    resultBody.textContent = body;
    downloadBtn.hidden = !canDownload;
  }

  ["dragenter", "dragover"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("is-drag");
    });
  });
  ["dragleave", "drop"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("is-drag");
    });
  });
  dropzone.addEventListener("drop", (e) => {
    const files = e.dataTransfer && e.dataTransfer.files;
    if (files && files[0]) {
      fileInput.files = files;
      updateDropLabel();
    }
  });
  fileInput.addEventListener("change", updateDropLabel);

  downloadBtn.addEventListener("click", () => {
    if (!lastBlob) return;
    const url = URL.createObjectURL(lastBlob);
    const a = document.createElement("a");
    a.href = url;
    a.download = lastName;
    a.click();
    URL.revokeObjectURL(url);
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    if (!content.value.trim() && !(fileInput.files && fileInput.files[0])) {
      showError("Paste a skill or upload a file first.");
      return;
    }
    setBusy(true, "Converting…");
    try {
      const res = await fetch("/api/convert", { method: "POST", body: buildFormData() });
      if (!res.ok) {
        let detail = "Conversion failed.";
        try {
          const err = await res.json();
          detail = err.detail || detail;
        } catch (_) {
          /* ignore */
        }
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }
      const reportHeader = res.headers.get("X-USC-Report");
      const report = reportHeader
        ? JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(reportHeader), (c) => c.charCodeAt(0))))
        : null;
      lastBlob = await res.blob();
      const dispo = res.headers.get("Content-Disposition") || "";
      const match = /filename="([^"]+)"/.exec(dispo);
      lastName = match ? match[1] : "skill.zip";
      showResult(
        `${report?.skill || "Skill"} → ${report?.target || "target"}`,
        report ? formatReport(report) : "Package ready.",
        true
      );
    } catch (err) {
      showError(err.message || String(err));
      result.hidden = true;
    } finally {
      setBusy(false);
    }
  });

  analyzeBtn.addEventListener("click", async () => {
    showError("");
    if (!content.value.trim() && !(fileInput.files && fileInput.files[0])) {
      showError("Paste a skill or upload a file first.");
      return;
    }
    setBusy(true, "Analyzing…");
    try {
      const res = await fetch("/api/analyze", { method: "POST", body: buildFormData() });
      if (!res.ok) {
        let detail = "Analyze failed.";
        try {
          const err = await res.json();
          detail = err.detail || detail;
        } catch (_) {
          /* ignore */
        }
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }
      const data = await res.json();
      const issues = (data.issues || []).map((i) => `  - ${i.message}`).join("\n") || "  none";
      const security =
        (data.security || []).map((s) => `  [${s.severity}] ${s.message}`).join("\n") || "  none";
      lastBlob = null;
      showResult(
        `Analyze · ${data.detection.platform}`,
        [
          `Detected: ${data.detection.platform} (${data.detection.confidence}%)`,
          `Quality: ${data.quality}/100`,
          "",
          "Issues:",
          issues,
          "",
          "Security:",
          security,
        ].join("\n"),
        false
      );
    } catch (err) {
      showError(err.message || String(err));
    } finally {
      setBusy(false);
    }
  });
})();
