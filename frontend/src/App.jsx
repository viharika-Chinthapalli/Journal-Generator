import { useState, useRef } from "react";
import axios from "axios";

const API_BASE = "http://localhost:8000";

const WEEKS = Array.from({ length: 10 }, (_, i) => i + 1);

const STEPS = [
  { id: 1, label: "Upload Syllabus" },
  { id: 2, label: "Select Week" },
  { id: 3, label: "Journal Type" },
  { id: 4, label: "Generate" },
];

export default function App() {
  const [step, setStep] = useState(1);
  const [syllabus, setSyllabus] = useState(null);
  const [week, setWeek] = useState(null);
  const [journalType, setJournalType] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [preview, setPreview] = useState(null);
  const [hasLab, setHasLab] = useState(true); // false = maths/theory-only → hide RLJ
  const fileRef = useRef();

  const handleFile = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    if (!f.name.endsWith(".docx")) {
      setError("Please upload a .docx file");
      return;
    }
    setSyllabus(f);
    setError("");
    setStep(2);

    // Detect whether the syllabus has a lab component.
    // Maths and theory-only subjects return has_lab: false → hide RLJ option.
    try {
      const form = new FormData();
      form.append("syllabus", f);
      const res = await axios.post(`${API_BASE}/subject-type`, form);
      setHasLab(res.data.has_lab);
      // If user had previously selected RLJ but now uploads a no-lab syllabus, reset type
      if (!res.data.has_lab && journalType === "RLJ") {
        setJournalType(null);
      }
    } catch {
      // If the check fails, default to showing both options (safe fallback)
      setHasLab(true);
    }
  };

  const handleWeek = (w) => {
    setWeek(w);
    setStep(3);
  };

  const handleType = (t) => {
    setJournalType(t);
    setStep(4);
  };

  const handlePreview = async () => {
    if (!syllabus || !week) return;
    setLoading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("syllabus", syllabus);
      form.append("week", week);
      const res = await axios.post(`${API_BASE}/extract-only`, form);
      setPreview(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Preview failed");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (!syllabus || !week || !journalType) return;
    setLoading(true);
    setError("");
    setSuccess(false);
    try {
      const form = new FormData();
      form.append("syllabus", syllabus);
      form.append("week", week);
      form.append("journal_type", journalType);

      const res = await axios.post(`${API_BASE}/generate`, form, {
        responseType: "blob",
      });

      // Trigger browser download
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      const disposition = res.headers["content-disposition"];
      const fname = disposition
        ? disposition.split("filename=")[1]?.replace(/"/g, "")
        : `Week${week}_${journalType}.xlsx`;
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
          setError(json.detail || "Generation failed");
        } catch {
          setError("Generation failed");
        }
      } else {
        setError(e.response?.data?.detail || "Generation failed");
      }
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setSyllabus(null);
    setWeek(null);
    setJournalType(null);
    setStep(1);
    setError("");
    setSuccess(false);
    setPreview(null);
    setHasLab(true);
    if (fileRef.current) fileRef.current.value = "";
  };

  const canGenerate = syllabus && week && journalType;

  return (
    <div className="app-bg">
      {/* Decorative grid */}
      <div className="grid-overlay" />

      <div className="container">
        {/* Header */}
        <header className="header">
          <div className="header-icon">
            <svg
              width="28"
              height="28"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
          </div>
          <div>
            <h1 className="title">Journal Generator</h1>
            <p className="subtitle">
              Generate RJ & RLJ Excel documents from any syllabus
            </p>
          </div>
        </header>

        {/* Step indicator */}
        <div className="steps-bar">
          {STEPS.map((s, i) => (
            <div key={s.id} className="step-item">
              <div
                className={`step-dot ${step >= s.id ? "active" : ""} ${step > s.id ? "done" : ""}`}
              >
                {step > s.id ? (
                  <svg
                    width="12"
                    height="12"
                    viewBox="0 0 12 12"
                    fill="none"
                    stroke="white"
                    strokeWidth="2"
                  >
                    <polyline points="2 6 5 9 10 3" />
                  </svg>
                ) : (
                  s.id
                )}
              </div>
              <span className={`step-label ${step >= s.id ? "active" : ""}`}>
                {s.label}
              </span>
              {i < STEPS.length - 1 && (
                <div className={`step-line ${step > s.id ? "done" : ""}`} />
              )}
            </div>
          ))}
        </div>

        {/* Main card */}
        <div className="card">
          {/* STEP 1: Upload */}
          <section
            className={`section ${step === 1 ? "visible" : step > 1 ? "completed" : "hidden"}`}
          >
            <div className="section-header">
              <span className="section-num">01</span>
              <h2 className="section-title">Upload Syllabus</h2>
              {step > 1 && (
                <button className="change-btn" onClick={() => setStep(1)}>
                  Change
                </button>
              )}
            </div>

            {step === 1 ? (
              <div
                className="dropzone"
                onClick={() => fileRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const f = e.dataTransfer.files[0];
                  if (f) handleFile({ target: { files: [f] } });
                }}
              >
                <div className="dropzone-icon">
                  <svg
                    width="40"
                    height="40"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.5"
                  >
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                </div>
                <p className="dropzone-text">
                  Drop your syllabus here or{" "}
                  <span className="link">browse</span>
                </p>
                <p className="dropzone-hint">.docx files only</p>
                <input
                  ref={fileRef}
                  type="file"
                  accept=".docx"
                  onChange={handleFile}
                  style={{ display: "none" }}
                />
              </div>
            ) : (
              <div className="selected-file">
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                </svg>
                <span>{syllabus?.name}</span>
                <span className="file-size">
                  ({(syllabus?.size / 1024).toFixed(1)} KB)
                </span>
              </div>
            )}
          </section>

          <div className="divider" />

          {/* STEP 2: Week */}
          <section className={`section ${step >= 2 ? "visible" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">02</span>
              <h2 className="section-title">Select Week</h2>
              {week && step > 2 && (
                <button className="change-btn" onClick={() => setStep(2)}>
                  Change
                </button>
              )}
            </div>

            {step >= 2 && (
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
          </section>

          <div className="divider" />

          {/* STEP 3: Journal Type */}
          <section className={`section ${step >= 3 ? "visible" : "hidden"}`}>
            <div className="section-header">
              <span className="section-num">03</span>
              <h2 className="section-title">Journal Type</h2>
              {journalType && step > 3 && (
                <button className="change-btn" onClick={() => setStep(3)}>
                  Change
                </button>
              )}
            </div>

            {step >= 3 && (
              <div className="type-grid">
                <button
                  className={`type-btn ${journalType === "RJ" ? "selected" : ""}`}
                  onClick={() => handleType("RJ")}
                >
                  <div className="type-icon">📓</div>
                  <div className="type-label">Reflective Journal</div>
                  <div className="type-desc">
                    Theory-based reflection on class content
                  </div>
                </button>
                {hasLab ? (
                  <button
                    className={`type-btn ${journalType === "RLJ" ? "selected" : ""}`}
                    onClick={() => handleType("RLJ")}
                  >
                    <div className="type-icon">🔬</div>
                    <div className="type-label">Reflective Lab Journal</div>
                    <div className="type-desc">
                      Lab experiment & hands-on activity reflection
                    </div>
                  </button>
                ) : (
                  <div className="type-btn type-btn-disabled">
                    <div className="type-icon">🔬</div>
                    <div className="type-label">Reflective Lab Journal</div>
                    <div className="type-desc type-desc-muted">
                      Not available — this syllabus has no lab component
                    </div>
                    <div className="type-badge-na">Not Available</div>
                  </div>
                )}
              </div>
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
                {/* Summary */}
                <div className="summary">
                  <div className="summary-item">
                    <span className="summary-label">Syllabus</span>
                    <span className="summary-value">{syllabus?.name}</span>
                  </div>
                  <div className="summary-item">
                    <span className="summary-label">Week</span>
                    <span className="summary-value">Week {week}</span>
                  </div>
                  <div className="summary-item">
                    <span className="summary-label">Type</span>
                    <span className="summary-value">
                      {journalType === "RJ"
                        ? "Reflective Journal"
                        : "Reflective Lab Journal"}
                    </span>
                  </div>
                </div>

                {/* Preview button */}
                {!preview && (
                  <button
                    className="btn btn-secondary"
                    onClick={handlePreview}
                    disabled={loading}
                  >
                    {loading ? <Spinner /> : "🔍 Preview Extracted Module"}
                  </button>
                )}

                {/* Preview result */}
                {preview && (
                  <div className="preview-box">
                    <div className="preview-header">
                      <span>Extracted Module Data</span>
                      <button
                        className="preview-close"
                        onClick={() => setPreview(null)}
                      >
                        ✕
                      </button>
                    </div>
                    <div className="preview-row">
                      <b>Subject:</b> {preview.subject_name}
                    </div>
                    <div className="preview-row">
                      <b>Module:</b> {preview.module_number} —{" "}
                      {preview.module_name}
                    </div>
                    <div className="preview-row">
                      <b>Lab:</b> {preview.lab_title}
                    </div>
                    <div className="preview-row">
                      <b>Topics:</b>
                      <ul className="preview-list">
                        {preview.topics?.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="preview-row">
                      <b>Keywords:</b> {preview.scope_keywords?.join(", ")}
                    </div>
                  </div>
                )}

                {/* Error */}
                {error && (
                  <div className="error-box">
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <circle cx="12" cy="12" r="10" />
                      <line x1="12" y1="8" x2="12" y2="12" />
                      <line x1="12" y1="16" x2="12.01" y2="16" />
                    </svg>
                    {error}
                  </div>
                )}

                {/* Success */}
                {success && (
                  <div className="success-box">
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                    Excel document generated and downloaded successfully!
                  </div>
                )}

                {/* Generate button */}
                <button
                  className={`btn btn-primary ${loading ? "loading" : ""}`}
                  onClick={handleGenerate}
                  disabled={loading || !canGenerate}
                >
                  {loading ? (
                    <>
                      <Spinner />
                      <span>Generating... (~15 sec)</span>
                    </>
                  ) : (
                    <>
                      <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                      >
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                        <polyline points="7 10 12 15 17 10" />
                        <line x1="12" y1="15" x2="12" y2="3" />
                      </svg>
                      Generate & Download Excel
                    </>
                  )}
                </button>

                <button className="btn btn-ghost" onClick={reset}>
                  ↩ Start Over
                </button>
              </>
            )}
          </section>
        </div>

        {/* Footer */}
        <footer className="footer">
          Powered by Claude claude-sonnet-4-6 · FastAPI · openpyxl
        </footer>
      </div>
    </div>
  );
}

function Spinner() {
  return (
    <svg
      className="spinner"
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
    </svg>
  );
}
