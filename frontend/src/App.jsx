import { useState, useRef } from "react";
import axios from "axios";

const API_BASE = (process.env.REACT_APP_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  ""
);

const WEEKS = Array.from({ length: 10 }, (_, i) => i + 1);
const ASSIGNMENTS = [1, 2, 3, 4, 5];

const STEPS = [
  { id: 1, label: "Content Type" },
  { id: 2, label: "Upload Module" },
  { id: 3, label: "Configure" },
  { id: 4, label: "Generate" },
];

const CONTENT_LABELS = {
  RJ: "Reflective Journal",
  RLJ: "Reflective Lab Journal",
  Assignments: "Assignments",
};

/** Weeks / modules required for selected assignments (2 per assignment). */
function weeksForAssignments(assignments) {
  const weeks = new Set();
  for (const n of assignments) {
    weeks.add(2 * n - 1);
    weeks.add(2 * n);
  }
  return [...weeks].sort((a, b) => a - b);
}

function formatApiError(detail) {
  if (!detail) return "Request failed";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((e) => (typeof e === "string" ? e : e.msg || JSON.stringify(e)))
      .join("; ");
  }
  if (typeof detail === "object" && detail.msg) return detail.msg;
  return String(detail);
}

export default function App() {
  const [step, setStep] = useState(1);
  const [contentType, setContentType] = useState(null);
  const [syllabus, setSyllabus] = useState(null);
  const [week, setWeek] = useState(null);
  const [selectedAssignments, setSelectedAssignments] = useState([]);
  const [moduleFiles, setModuleFiles] = useState({});
  const [questionsDoc, setQuestionsDoc] = useState(null);
  const [answersDoc, setAnswersDoc] = useState(null);
  const [templateDocUrl, setTemplateDocUrl] = useState("");
  const [sampleSolutionUrl, setSampleSolutionUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [checkingFile, setCheckingFile] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [sheetLink, setSheetLink] = useState(null);
  const [showPortalModal, setShowPortalModal] = useState(false);
  const [portalLoading, setPortalLoading] = useState(false);
  const [portalMessage, setPortalMessage] = useState("");
  const [portalError, setPortalError] = useState("");
  const [loadMode, setLoadMode] = useState("new_topic");
  const [parentResourceId, setParentResourceId] = useState("");
  const [outputFormat, setOutputFormat] = useState("google");
  const [preview, setPreview] = useState(null);
  const [hasLab, setHasLab] = useState(true);
  const fileRef = useRef();
  const questionsRef = useRef();
  const answersRef = useRef();

  const isAssignments = contentType === "Assignments";

  const handleContentType = (t) => {
    setContentType(t);
    setWeek(null);
    setSelectedAssignments([]);
    setModuleFiles({});
    setQuestionsDoc(null);
    setAnswersDoc(null);
    setSyllabus(null);
    setError("");
    setStep(t === "Assignments" ? 3 : 2);
  };

  const rejectUpload = (message) => {
    setSyllabus(null);
    setError(message);
    if (fileRef.current) fileRef.current.value = "";
  };

  const handleFile = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    const ext = (f.name.split(".").pop() || "").toLowerCase();
    const typeLabels = {
      xlsx: "Excel",
      xls: "Excel",
      csv: "CSV",
      pptx: "PowerPoint",
      ppt: "PowerPoint",
      png: "an image",
      jpg: "an image",
      jpeg: "an image",
      gif: "an image",
      webp: "an image",
      zip: "a zip file",
      rar: "an archive",
      txt: "a text file",
      doc: "an old Word .doc file",
    };
    if (ext !== "docx" && ext !== "pdf") {
      const kind = typeLabels[ext] || `"${ext || "unknown"}" file`;
      rejectUpload(
        `This is not a syllabus (${kind}). Upload a course module syllabus as .docx or .pdf only.`
      );
      return;
    }
    if (!f.size) {
      rejectUpload("This file is empty. Upload a course syllabus with module content.");
      return;
    }
    setError("");
    setCheckingFile(true);
    try {
      const form = new FormData();
      form.append("syllabus", f);
      const res = await axios.post(`${API_BASE}/subject-type`, form);
      setSyllabus(f);
      setStep(3);
      if (contentType === "RLJ") {
        setHasLab(res.data.has_lab);
        if (!res.data.has_lab) {
          setError("This syllabus has no lab component — choose Reflective Journal instead.");
          setContentType("RJ");
        }
      }
    } catch (err) {
      const status = err.response?.status;
      const detail = formatApiError(err.response?.data?.detail);
      if (status === 400 || status === 422) {
        rejectUpload(
          detail && detail !== "Request failed"
            ? detail
            : "This file is not a proper course syllabus. Upload a module or BOS syllabus only."
        );
        return;
      }
      rejectUpload(
        "Could not check this file. Start the backend on port 8000, then upload the syllabus again."
      );
    } finally {
      setCheckingFile(false);
    }
  };

  const handleWeek = (w) => {
    setWeek(w);
    setStep(4);
  };

  const toggleAssignment = (n) => {
    setSelectedAssignments((prev) => {
      const next = prev.includes(n)
        ? prev.filter((x) => x !== n)
        : [...prev, n].sort((a, b) => a - b);
      const stillNeeded = new Set(weeksForAssignments(next));
      setModuleFiles((files) => {
        const kept = {};
        for (const w of stillNeeded) {
          if (files[w]) kept[w] = files[w];
        }
        return kept;
      });
      return next;
    });
  };

  const setModuleFile = (weekNum, file) => {
    setModuleFiles((prev) => {
      const next = { ...prev };
      if (file) next[weekNum] = file;
      else delete next[weekNum];
      return next;
    });
  };

  const handleAssignmentsContinue = () => {
    if (selectedAssignments.length === 0) {
      setError("Select at least one assignment");
      return;
    }
    const needed = weeksForAssignments(selectedAssignments);
    const missing = needed.filter((w) => !moduleFiles[w]);
    if (missing.length > 0) {
      setError(`Upload a PDF/DOCX for module week(s): ${missing.join(", ")}`);
      return;
    }
    if (!questionsDoc || !answersDoc) {
      setError("Upload both questions and answers documents");
      return;
    }
    setError("");
    setStep(4);
  };

  const handlePreview = async () => {
    if (!syllabus || !week || isAssignments) return;
    setLoading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("syllabus", syllabus);
      form.append("week", week);
      const res = await axios.post(`${API_BASE}/extract-only`, form);
      setPreview(res.data);
    } catch (e) {
      setError(formatApiError(e.response?.data?.detail) || "Preview failed");
    } finally {
      setLoading(false);
    }
  };

  const finishGoogleSuccess = (data) => {
    setSheetLink(data);
    setSuccess(true);
    setShowPortalModal(true);
    setPortalMessage("");
    setPortalError("");
  };

  const handleGenerate = async () => {
    if (!contentType) return;
    if (!isAssignments && !syllabus) return;
    if (!isAssignments && !week) return;
    if (isAssignments && selectedAssignments.length === 0) return;

    setLoading(true);
    setError("");
    setSuccess(false);
    setSheetLink(null);
    setShowPortalModal(false);
    setPortalLoading(false);
    setPortalMessage("");
    setPortalError("");

    try {
      const form = new FormData();
      if (templateDocUrl.trim()) form.append("template_doc_url", templateDocUrl.trim());
      if (sampleSolutionUrl.trim()) {
        form.append("sample_solution_url", sampleSolutionUrl.trim());
      }

      let endpoint = `${API_BASE}/generate`;

      if (isAssignments) {
        endpoint = `${API_BASE}/generate-assignments`;
        const weeks = weeksForAssignments(selectedAssignments);
        form.append("module_weeks", weeks.join(","));
        form.append("assignments", selectedAssignments.join(","));
        form.append("output_format", outputFormat);
        form.append("template_doc_url", templateDocUrl.trim());
        if (sampleSolutionUrl.trim()) {
          form.append("sample_solution_url", sampleSolutionUrl.trim());
        }
        weeks.forEach((w) => {
          const file = moduleFiles[w];
          form.append("module_files", file, file.name);
        });
        form.append("questions_doc", questionsDoc, questionsDoc.name);
        form.append("answers_doc", answersDoc, answersDoc.name);
      } else {
        form.append("syllabus", syllabus);
        form.append("week", week);
        form.append("journal_type", contentType);
        form.append("output_format", outputFormat);
      }

      form.append("load_mode", loadMode);
      form.append("parent_resource_id", parentResourceId.trim());

      if (outputFormat === "google") {
        const res = await axios.post(endpoint, form, { timeout: 300000 });
        finishGoogleSuccess(res.data);
        return;
      }

      const res = await axios.post(endpoint, form, {
        responseType: "blob",
        timeout: 300000,
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      const disposition = res.headers["content-disposition"];
      const fname = disposition
        ? disposition.split("filename=")[1]?.replace(/"/g, "")
        : isAssignments
          ? `Assignments.xlsx`
          : `Week${week}_${contentType}.xlsx`;
      link.setAttribute("download", fname);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setSuccess(true);
    } catch (e) {
      if (e.response?.data instanceof Blob) {
        const text = await e.response.data.text();
        try {
          const json = JSON.parse(text);
          setError(formatApiError(json.detail) || "Generation failed");
        } catch {
          setError("Generation failed");
        }
      } else {
        setError(formatApiError(e.response?.data?.detail) || "Generation failed");
      }
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setContentType(null);
    setSyllabus(null);
    setWeek(null);
    setSelectedAssignments([]);
    setModuleFiles({});
    setQuestionsDoc(null);
    setAnswersDoc(null);
    setTemplateDocUrl("");
    setSampleSolutionUrl("");
    setStep(1);
    setError("");
    setSuccess(false);
    setPreview(null);
    setSheetLink(null);
    setShowPortalModal(false);
    setPortalLoading(false);
    setPortalMessage("");
    setPortalError("");
    setLoadMode("new_topic");
    setParentResourceId("");
    setHasLab(true);
    if (fileRef.current) fileRef.current.value = "";
    if (questionsRef.current) questionsRef.current.value = "";
    if (answersRef.current) answersRef.current.value = "";
  };

  const handlePortalLoad = async () => {
    if (!sheetLink?.title) return;
    const resourceIds = sheetLink.resource_ids || [];
    if (!resourceIds.length) {
      setPortalError("No resource IDs from sheet — regenerate the Google Sheet first.");
      return;
    }
    setPortalLoading(true);
    setPortalError("");
    setPortalMessage("");
    try {
      const res = await axios.post(
        `${API_BASE}/load-to-portal`,
        { spread_sheet_name: sheetLink.title, resource_ids: resourceIds },
        { timeout: 660000 }
      );
      setPortalMessage(
        res.data.message || "Sheet loaded and resources unlocked in portal."
      );
    } catch (e) {
      setPortalError(formatApiError(e.response?.data?.detail) || "Failed to load sheet in portal");
    } finally {
      setPortalLoading(false);
    }
  };

  const closePortalModal = () => {
    if (portalLoading) return;
    setShowPortalModal(false);
  };

  const requiredModuleWeeks = weeksForAssignments(selectedAssignments);
  const canGenerate = isAssignments
    ? selectedAssignments.length > 0 &&
      requiredModuleWeeks.every((w) => moduleFiles[w]) &&
      questionsDoc &&
      answersDoc &&
      parentResourceId.trim()
    : syllabus && week && contentType && parentResourceId.trim();

  const generateBlockers = [];
  if (isAssignments) {
    if (!selectedAssignments.length) generateBlockers.push("select at least one assignment");
    const missingMods = requiredModuleWeeks.filter((w) => !moduleFiles[w]);
    if (missingMods.length) generateBlockers.push(`upload module file(s) for week(s) ${missingMods.join(", ")}`);
    if (!questionsDoc) generateBlockers.push("upload questions document");
    if (!answersDoc) generateBlockers.push("upload answers document");
    if (!parentResourceId.trim()) generateBlockers.push("enter Course ID or Topic ID");
  } else {
    if (!syllabus) generateBlockers.push("upload module file");
    if (!week) generateBlockers.push("select a week");
    if (!contentType) generateBlockers.push("select content type");
    if (!parentResourceId.trim()) generateBlockers.push("enter Course ID or Topic ID");
  }

  const generateButtonLabel = isAssignments
    ? outputFormat === "google"
      ? `Create Google Sheet — Assignments ${selectedAssignments.join(", ")}`
      : `Download Excel — Assignments ${selectedAssignments.join(", ")}`
    : outputFormat === "google"
      ? `Create Google Sheet — Week ${week} ${contentType}`
      : `Download Excel — Week ${week} ${contentType}`;

  const assignmentModuleHint = (n) => {
    const a = 2 * n - 1;
    const b = 2 * n;
    return `Modules ${a} & ${b}`;
  };

  const isStepDone = (id) => step > id || (isAssignments && id === 2 && step >= 3);
  const isStepActive = (id) => {
    if (isAssignments && id === 2) return false;
    return step >= id && !isStepDone(id);
  };

  return (
    <div className="app-bg">
      <div className="grid-overlay" />

      <div className="container">
        <header className="header">
          <div className="header-icon">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
            </svg>
          </div>
          <div>
            <h1 className="title">Journal Generator</h1>
            <p className="subtitle">
              Generate RJ, RLJ & Assignment platform sheets with AI evaluation
            </p>
          </div>
        </header>

        <div className="steps-bar">
          {STEPS.map((s, i) => (
            <div key={s.id} className="step-item">
              <div className={`step-dot ${isStepActive(s.id) ? "active" : ""} ${isStepDone(s.id) ? "done" : ""}`}>
                {isStepDone(s.id) ? (
                  <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="white" strokeWidth="2">
                    <polyline points="2 6 5 9 10 3" />
                  </svg>
                ) : (
                  s.id
                )}
              </div>
              <span className={`step-label ${isStepActive(s.id) || isStepDone(s.id) ? "active" : ""}`}>{s.label}</span>
              {i < STEPS.length - 1 && <div className={`step-line ${isStepDone(s.id) ? "done" : ""}`} />}
            </div>
          ))}
        </div>

        <div className="card">
          {/* STEP 1: Content Type */}
          <section className={`section ${step === 1 ? "visible" : step > 1 ? "completed" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">01</span>
              <h2 className="section-title">Content Type</h2>
              {step > 1 && (
                <button className="change-btn" onClick={() => setStep(1)}>
                  Change
                </button>
              )}
            </div>

            {step === 1 && (
              <div className="type-grid">
                <button
                  className={`type-btn ${contentType === "RJ" ? "selected" : ""}`}
                  onClick={() => handleContentType("RJ")}
                >
                  <div className="type-icon">📓</div>
                  <div className="type-label">Reflective Journal</div>
                  <div className="type-desc">Theory-based reflection — one module per week</div>
                </button>
                <button
                  className={`type-btn ${contentType === "RLJ" ? "selected" : ""}`}
                  onClick={() => handleContentType("RLJ")}
                >
                  <div className="type-icon">🔬</div>
                  <div className="type-label">Reflective Lab Journal</div>
                  <div className="type-desc">Lab experiment reflection — requires lab syllabus</div>
                </button>
                <button
                  className={`type-btn ${contentType === "Assignments" ? "selected" : ""}`}
                  onClick={() => handleContentType("Assignments")}
                >
                  <div className="type-icon">📝</div>
                  <div className="type-label">Assignments</div>
                  <div className="type-desc">
                    Quiz/Assignment per 2 modules — upload Q&A docs, AI evaluates PDFs
                  </div>
                </button>
              </div>
            )}

            {step > 1 && contentType && (
              <div className="selected-file">
                <span>{CONTENT_LABELS[contentType]}</span>
              </div>
            )}
          </section>

          <div className="divider" />

          {/* STEP 2: Upload module (RJ / RLJ only) */}
          <section className={`section ${step >= 2 && !isAssignments ? "visible" : isAssignments && step >= 3 ? "completed" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">02</span>
              <h2 className="section-title">Upload Module</h2>
              {step > 2 && !isAssignments && (
                <button className="change-btn" onClick={() => setStep(2)}>
                  Change
                </button>
              )}
            </div>

            {step === 2 && !isAssignments ? (
              <>
              <div
                className="dropzone"
                onClick={() => !checkingFile && fileRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (checkingFile) return;
                  const f = e.dataTransfer.files[0];
                  if (f) handleFile({ target: { files: [f] } });
                }}
              >
                <div className="dropzone-icon">
                  <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                </div>
                <p className="dropzone-text">
                  {checkingFile
                    ? "Checking file…"
                    : <>Drop the module document here or <span className="link">browse</span></>}
                </p>
                <p className="dropzone-hint">
                  Course syllabus only (.docx or .pdf). Other files, question papers, and empty docs are rejected.
                </p>
                <input ref={fileRef} type="file" onChange={handleFile} style={{ display: "none" }} />
              </div>
              {error && <div className="error-box">{error}</div>}
              </>
            ) : step > 2 && !isAssignments ? (
              <div className="selected-file">
                <span>{syllabus?.name}</span>
                <span className="file-size">({(syllabus?.size / 1024).toFixed(1)} KB)</span>
              </div>
            ) : isAssignments && step >= 3 ? (
              <p className="dropzone-hint">
                Assignments use module PDFs/DOCX uploaded in step 3 — no separate syllabus file.
              </p>
            ) : null}
          </section>

          <div className="divider" />

          {/* STEP 3: Configure */}
          <section className={`section ${step >= 3 ? "visible" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">03</span>
              <h2 className="section-title">
                {isAssignments ? "Assignments & Documents" : "Select Week"}
              </h2>
              {step > 3 && (
                <button className="change-btn" onClick={() => setStep(3)}>
                  Change
                </button>
              )}
            </div>

            {step >= 3 && !isAssignments && (
              <div className="week-grid">
                {WEEKS.map((w) => (
                  <button
                    key={w}
                    className={`week-btn ${week === w ? "selected" : ""}`}
                    onClick={() => handleWeek(w)}
                  >
                    W{w}
                  </button>
                ))}
              </div>
            )}

            {step >= 3 && isAssignments && (
              <>
                <p className="dropzone-hint" style={{ marginBottom: 12 }}>
                  Each assignment covers 2 modules (Assignment 1 → Modules 1 &amp; 2). Upload one
                  PDF/DOCX per module.
                </p>
                <div className="week-grid">
                  {ASSIGNMENTS.map((n) => (
                    <button
                      key={n}
                      className={`week-btn ${selectedAssignments.includes(n) ? "selected" : ""}`}
                      onClick={() => toggleAssignment(n)}
                      type="button"
                    >
                      A{n}
                      <span className="week-sub">{assignmentModuleHint(n)}</span>
                    </button>
                  ))}
                </div>

                {selectedAssignments.length > 0 && (
                  <div className="module-uploads">
                    <p className="module-uploads-title">
                      Module files ({requiredModuleWeeks.length} required)
                    </p>
                    {requiredModuleWeeks.map((w) => (
                      <label key={w} className="file-upload-label">
                        <span>
                          Module {w} — Week {w} (.pdf or .docx)
                        </span>
                        <input
                          type="file"
                          accept=".pdf,.docx"
                          onChange={(e) => setModuleFile(w, e.target.files[0] || null)}
                        />
                        {moduleFiles[w] ? moduleFiles[w].name : "Choose file"}
                      </label>
                    ))}
                  </div>
                )}

                <div className="file-upload-row">
                  <label className="file-upload-label">
                    <span>Questions document (.docx or .pdf)</span>
                    <input
                      ref={questionsRef}
                      type="file"
                      accept=".pdf,.docx"
                      onChange={(e) => setQuestionsDoc(e.target.files[0] || null)}
                    />
                    {questionsDoc ? questionsDoc.name : "Choose file"}
                  </label>
                  <label className="file-upload-label">
                    <span>Answers document (.docx or .pdf)</span>
                    <input
                      ref={answersRef}
                      type="file"
                      accept=".pdf,.docx"
                      onChange={(e) => setAnswersDoc(e.target.files[0] || null)}
                    />
                    {answersDoc ? answersDoc.name : "Choose file"}
                  </label>
                </div>

                {error && step === 3 && <div className="error-box">{error}</div>}

                {step === 3 && (
                  <button className="btn btn-secondary" onClick={handleAssignmentsContinue} type="button">
                    Continue to Generate →
                  </button>
                )}
              </>
            )}
          </section>

          <div className="divider" />

          {/* STEP 4: Generate */}
          <section className={`section ${step >= 4 ? "visible" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">04</span>
              <h2 className="section-title">Generate Document</h2>
            </div>

            {step >= 4 && (
              <>
                <div className="summary">
                  <div className="summary-item">
                    <span className="summary-label">Type</span>
                    <span className="summary-value">{CONTENT_LABELS[contentType]}</span>
                  </div>
                  {isAssignments ? (
                    <>
                      <div className="summary-item">
                        <span className="summary-label">Modules</span>
                        <span className="summary-value">
                          Weeks {requiredModuleWeeks.join(", ")} ({requiredModuleWeeks.length}{" "}
                          files)
                        </span>
                      </div>
                      <div className="summary-item">
                        <span className="summary-label">Assignments</span>
                        <span className="summary-value">{selectedAssignments.join(", ")}</span>
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="summary-item">
                        <span className="summary-label">Module</span>
                        <span className="summary-value">{syllabus?.name}</span>
                      </div>
                      <div className="summary-item">
                        <span className="summary-label">Week</span>
                        <span className="summary-value">Week {week}</span>
                      </div>
                    </>
                  )}
                  <div className="summary-item">
                    <span className="summary-label">Output</span>
                    <span className="summary-value">
                      {outputFormat === "google" ? "Google Sheet" : "Excel (.xlsx)"}
                    </span>
                  </div>
                </div>

                <div className="template-url-fields">
                  <p className="dropzone-hint" style={{ marginBottom: 8 }}>
                    ResourcesData <strong>parent_resources</strong> — where new content attaches in the portal.
                  </p>
                  <div className="type-grid" style={{ marginBottom: 12 }}>
                    <button
                      className={`type-btn ${loadMode === "new_topic" ? "selected" : ""}`}
                      onClick={() => setLoadMode("new_topic")}
                      type="button"
                    >
                      <div className="type-label">New topic</div>
                      <div className="type-desc">Under an existing course</div>
                    </button>
                    <button
                      className={`type-btn ${loadMode === "existing_topic" ? "selected" : ""}`}
                      onClick={() => setLoadMode("existing_topic")}
                      type="button"
                    >
                      <div className="type-label">Existing topic</div>
                      <div className="type-desc">Add under a topic already on portal</div>
                    </button>
                  </div>
                  <label className="url-field">
                    <span>
                      {loadMode === "new_topic" ? "Course ID" : "Existing topic ID"}
                    </span>
                    <input
                      type="text"
                      placeholder="UUID for parent_resources in ResourcesData"
                      value={parentResourceId}
                      onChange={(e) => setParentResourceId(e.target.value)}
                    />
                  </label>
                  <label className="url-field">
                    <span>Submission template URL (optional)</span>
                    <input
                      type="url"
                      placeholder="AWS / Google Doc link for ProjectLearningResources"
                      value={templateDocUrl}
                      onChange={(e) => setTemplateDocUrl(e.target.value)}
                    />
                  </label>
                  <label className="url-field">
                    <span>Sample solution URL (optional)</span>
                    <input
                      type="url"
                      placeholder="Link shown in ProjectLearningResources"
                      value={sampleSolutionUrl}
                      onChange={(e) => setSampleSolutionUrl(e.target.value)}
                    />
                  </label>
                </div>

                <div className="type-grid" style={{ marginBottom: "16px" }}>
                  <button
                    className={`type-btn ${outputFormat === "google" ? "selected" : ""}`}
                    onClick={() => setOutputFormat("google")}
                    type="button"
                  >
                    <div className="type-icon">📊</div>
                    <div className="type-label">Google Sheet</div>
                    <div className="type-desc">Creates a new sheet in your Drive</div>
                  </button>
                  <button
                    className={`type-btn ${outputFormat === "excel" ? "selected" : ""}`}
                    onClick={() => setOutputFormat("excel")}
                    type="button"
                  >
                    <div className="type-icon">📁</div>
                    <div className="type-label">Excel Download</div>
                    <div className="type-desc">Download .xlsx file locally</div>
                  </button>
                </div>

                {!isAssignments && !preview && (
                  <button className="btn btn-secondary" onClick={handlePreview} disabled={loading} type="button">
                    {loading ? <Spinner /> : "🔍 Preview Extracted Module"}
                  </button>
                )}

                {preview && (
                  <div className="preview-box">
                    <div className="preview-header">
                      <span>Extracted Module Data</span>
                      <button className="preview-close" onClick={() => setPreview(null)} type="button">
                        ✕
                      </button>
                    </div>
                    <div className="preview-row">
                      <b>Subject:</b> {preview.subject_name}
                    </div>
                    <div className="preview-row">
                      <b>Module:</b> {preview.module_number} — {preview.module_name}
                    </div>
                    <div className="preview-row">
                      <b>Topics:</b>
                      <ul className="preview-list">
                        {preview.topics?.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}

                {error && <div className="error-box">{error}</div>}

                {success && sheetLink && (
                  <div className="success-box">
                    Google Sheet created!{" "}
                    <a href={sheetLink.url} target="_blank" rel="noopener noreferrer" className="link">
                      Open {sheetLink.title}
                    </a>
                    {!showPortalModal && !portalMessage && (
                      <div style={{ marginTop: 12 }}>
                        <button
                          className="btn btn-secondary"
                          onClick={() => {
                            setPortalError("");
                            setShowPortalModal(true);
                          }}
                          disabled={portalLoading}
                          type="button"
                        >
                          Load to learning portal
                        </button>
                      </div>
                    )}
                    {portalMessage && (
                      <p style={{ marginTop: 10, marginBottom: 0 }}>{portalMessage}</p>
                    )}
                  </div>
                )}

                {success && !sheetLink && (
                  <div className="success-box">Excel downloaded successfully!</div>
                )}

                {!canGenerate && !loading && generateBlockers.length > 0 && (
                  <p className="dropzone-hint" style={{ marginBottom: 12 }}>
                    Complete: {generateBlockers.join(" · ")}
                  </p>
                )}

                <button
                  className={`btn btn-primary ${loading ? "loading" : ""}`}
                  onClick={handleGenerate}
                  disabled={loading || !canGenerate}
                  type="button"
                >
                  {loading ? (
                    <>
                      <Spinner />
                      <span>Generating… (may take 1–2 min)</span>
                    </>
                  ) : (
                    generateButtonLabel
                  )}
                </button>

                <button className="btn btn-ghost" onClick={reset} type="button">
                  ↩ Start Over
                </button>
              </>
            )}
          </section>
        </div>

        <footer className="footer">Powered by Groq · FastAPI · Google Sheets</footer>
      </div>

      {showPortalModal && sheetLink && (
        <div className="modal-overlay">
          <div className="modal-card" role="dialog" aria-modal="true">
            <h2 className="modal-title">Load to learning portal?</h2>
            <p className="modal-text">
              Google Sheet <strong>{sheetLink.title}</strong> was created and shared with the
              learning-resource service account. Approve to load the sheet, then unlock resources
              for users.
            </p>
            <a href={sheetLink.url} target="_blank" rel="noopener noreferrer" className="link modal-link">
              Open sheet in Google Drive
            </a>
            {portalError && <div className="error-box modal-alert">{portalError}</div>}
            {portalMessage && <div className="success-box modal-alert">{portalMessage}</div>}
            <div className="modal-actions">
              {!portalMessage ? (
                <>
                  <button
                    className={`btn btn-primary ${portalLoading ? "loading" : ""}`}
                    onClick={handlePortalLoad}
                    disabled={portalLoading}
                    type="button"
                  >
                    {portalLoading ? (
                      <>
                        <Spinner />
                        <span>Loading in portal… (sheet load + unlock, may take several min)</span>
                      </>
                    ) : (
                      "Approve & load"
                    )}
                  </button>
                  <button className="btn btn-ghost" onClick={closePortalModal} disabled={portalLoading} type="button">
                    Not now
                  </button>
                </>
              ) : (
                <button className="btn btn-primary" onClick={closePortalModal} type="button">
                  Done
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Spinner() {
  return (
    <svg className="spinner" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
    </svg>
  );
}
