import { useEffect, useRef, useState } from "react";
import "./App.css";
import neighborhood from "./assets/neighborhood.webp";
import portalMark from "./assets/portal-mark.png";

const API_URL = "/api";

const urgencyLabels = {
  1: "Very Low",
  2: "Low",
  3: "Moderate",
  4: "High",
  5: "Critical",
};

const navItems = [
  { id: "home", icon: "⌂", label: "Home" },
  { id: "analyze", icon: "▤", label: "Submit complaint" },
  { id: "dashboard", icon: "▥", label: "Complaints" },
  { id: "departments", icon: "▦", label: "Departments" },
  { id: "evaluation", label: "Evaluation" },
  { id: "settings", icon: "⚙", label: "Settings" },
];

const trafficServices = new Set([
  "traffic police", "traffic management", "municipal traffic management",
  "municipal transport", "local transport authority", "road transport authority",
  "traffic and transport", "transport and traffic",
]);

function departmentGroup(label) {
  const name = label?.trim() || "Unspecified";
  const parts = name.toLowerCase().replace(/&/g, "and").split(/\s*[\/;|]\s*/);
  const trafficOnly = parts.every(part =>
    trafficServices.has(part.replace(/\s+department$/, "").replace(/\s+/g, " ").trim())
  );
  return trafficOnly ? "Traffic and transport" : name;
}

function App() {
  const [search, setSearch] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");
  useEffect(() => { document.title = "Civic Grievance Portal"; }, []);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("civiclens-theme") || "light",
  );
  const [page, setPage] = useState("home");
  const [complaint, setComplaint] = useState("");
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [dashboardLoading, setDashboardLoading] = useState(false);
  const [dashboardError, setDashboardError] = useState("");
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [location, setLocation] = useState(null);
  const [locationLoading, setLocationLoading] = useState(false);
  const [locationError, setLocationError] = useState("");
  const [showLocationModal, setShowLocationModal] = useState(false);
  const [locationSkipped, setLocationSkipped] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [mode, setMode] = useState("text");
  const fileInput = useRef(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("civiclens-theme", theme);
  }, [theme]);

  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  function handleImageChange(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setError("Please choose a valid image file.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Image size must be less than 10 MB.");
      event.target.value = "";
      return;
    }

    if (preview) URL.revokeObjectURL(preview);

    setImage(file);
    setPreview(URL.createObjectURL(file));
    setMode("image");
    setResult(null);
    setError("");
  }

  function removeImage() {
    if (preview) URL.revokeObjectURL(preview);
    setImage(null);
    setPreview("");
    if (fileInput.current) fileInput.current.value = "";
  }

  function resetForm() {
    setComplaint("");
    removeImage();
    setResult(null);
    setError("");
    setMode("text");
  }

  async function analyzeComplaint(event) {
    event.preventDefault();
    if (!location && !locationSkipped) {
      setShowLocationModal(true);
      return;
    }
    setError("");
    setResult(null);

    if (mode === "text" && !complaint.trim()) {
      setError("Please describe your civic complaint first.");
      return;
    }

    if (mode === "image" && !image) {
      setError("Please upload an image of your complaint.");
      return;
    }

    setLoading(true);

    try {
      let response;

      if (mode === "image") {
        const formData = new FormData();
        formData.append("file", image);
        if (location) {
          formData.append("latitude", location.latitude);
          formData.append("longitude", location.longitude);
        }

        response = await fetch(`${API_URL}/analyze-image`, {
          method: "POST",
          body: formData,
        });
      } else {
        response = await fetch(`${API_URL}/analyze`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            complaint: complaint.trim(),
            latitude: location?.latitude ?? null,
            longitude: location?.longitude ?? null,
          }),
        });
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "The server could not analyze this complaint.",
        );
      }

      setResult(data);
      setPage(current => current === "analyze" ? "result" : current);
    } catch (err) {
      if (err instanceof TypeError) {
        setError(
          "Cannot reach the backend or read its response. Check FastAPI, its CORS settings, and the browser console.",
        );
      } else {
        setError(err.message || "Something went wrong. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }
  const locationRequest = useRef(0);

  function dismissLocationPrompt() {
    locationRequest.current += 1;
    setLocationError("");
    setLocationLoading(false);
    setShowLocationModal(false);
  }

  function getCurrentLocation() {
    const request = ++locationRequest.current;
    if (!navigator.geolocation) {
      setLocationError("Geolocation is not supported by this browser.");
      return;
    }

    setLocationLoading(true);
    setLocationError("");

    navigator.geolocation.getCurrentPosition(
      (position) => {
        if (request !== locationRequest.current) return;
        setLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        });

        setLocationLoading(false);
        setShowLocationModal(false);
      },
      (error) => {
        if (request !== locationRequest.current) return;
        setLocationError(error.code === 3
          ? "Location took too long. Try again or continue without location."
          : error.message);
        setLocationLoading(false);
      },
      {
        enableHighAccuracy: false,
        timeout: 20000,
        maximumAge: 60000,
      },
    );
  }

  function openPage(nextPage) {
    setPage(nextPage);
    setError("");
  }
  async function fetchComplaints() {
    setDashboardLoading(true);
    setDashboardError("");

    try {
      const response = await fetch(`${API_URL}/complaints`);

      if (!response.ok) {
        throw new Error("Failed to fetch complaints.");
      }

      const data = await response.json();
      setComplaints(data);
    } catch (err) {
      setDashboardError(err.message);
    } finally {
      setDashboardLoading(false);
    }
  }
  async function deleteComplaint(id) {
    const confirmed = window.confirm(
      "Are you sure you want to permanently delete this complaint?",
    );

    if (!confirmed) return;

    try {
      const response = await fetch(`${API_URL}/complaints/${id}`, {
        method: "DELETE",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to delete complaint.");
      }

      await fetchComplaints();

      if (selectedComplaint?.id === id) {
        setSelectedComplaint(null);
        setPage("dashboard");
      }
    } catch (err) {
      alert(err.message);
    }
  }
  useEffect(() => {
    if (page === "dashboard" || page === "departments") {
      fetchComplaints();
    }
  }, [page]);

  const urgency = Number(result?.urgency);
  const urgencyLabel = urgencyLabels[urgency] || "Unclassified";
  const completedCount = complaints.length;
  const highUrgencyCount = complaints.filter(
    (item) => item.urgency >= 4,
  ).length;
  const groups = new Map();
  for (const item of complaints) {
    const name = departmentGroup(item.department);
    const group = groups.get(name) || { total: 0, high: 0 };
    group.total += 1;
    if (item.urgency >= 4) group.high += 1;
    groups.set(name, group);
  }
  const activeNav = { result: "analyze", "complaint-detail": "dashboard" }[page] || page;
  const visibleComplaints = complaints.filter(item =>
    (!departmentFilter || departmentGroup(item.department) === departmentFilter) &&
    [item.id, item.main_issue, item.department, departmentGroup(item.department), item.incident_location].join(" ").toLowerCase().includes(search.trim().toLowerCase())
  );
  return (
    <div className={`app-shell ${theme}-theme`}>
      <header className="masthead">
        <button className="masthead-brand" onClick={() => openPage("home")} aria-label="Civic Grievance Portal home">
          <img src={portalMark} alt="" /><span>Civic Grievance Portal</span>
        </button>
        <nav aria-label="Main navigation">
          {navItems.map(item => (
            <button key={item.id} aria-current={activeNav === item.id ? "page" : undefined}
              onClick={() => { setDepartmentFilter(""); setSearch(""); openPage(item.id); }}>
              {item.label}
            </button>
          ))}
        </nav>
      </header>
      <main className="main-area">
        <div key={page} className={page === "home" ? "landing" : "page-content interior"}>
          {page === "home" && (
            <>
              <section className="street-hero">
                <div className="street-intro">
                  <h1>Report a local issue</h1>
                  <p>A leaking water pipe, a broken streetlight, or an unsafe road can affect an entire neighborhood. Describe the issue or upload a photo to see the suggested department, urgency, and next steps.</p>
                  <div className="street-actions">
                    <button onClick={() => openPage("analyze")}>Submit a complaint</button>
                    <button onClick={() => openPage("dashboard")}>View complaints</button>
                  </div>
                </div>
                <div className="street-photo"><img src={neighborhood} alt="Tree-lined neighborhood street with pedestrians and a clock tower" /></div>
              </section>
              <blockquote className="street-quote">“Speak up for the street you walk, the water you use, and the neighborhood you call home.”</blockquote>
            </>
          )}

          {page === "analyze" && (
            <section className="case-entry">
              <header className="section-intro"><h2>Submit a new civic complaint</h2><p>Describe the issue or attach a photo for analysis.</p></header>
              <form className="panel input-panel" onSubmit={analyzeComplaint}>
                <div className="panel-heading">
                  
                  <div className="panel-title">
                    <h2>Issue details</h2>
                    
                  </div>
                  <span className="subtle-label">Choose one input</span>
                </div>

                <div className="input-tabs">
                  <button
                    type="button"
                    className={mode === "text" ? "tab active" : "tab"}
                    onClick={() => {
                      setMode("text");
                      setError("");
                    }}
                  >
                    <span>✎</span> Type complaint
                  </button>
                  <button
                    type="button"
                    className={mode === "image" ? "tab active" : "tab"}
                    onClick={() => {
                      setMode("image");
                      setError("");
                    }}
                  >
                    <span>▧</span> Upload image
                  </button>
                </div>

                {mode === "text" ? (
                  <div className="field-group">
                    <div className="field-label-row">
                      <label htmlFor="complaint-text">Complaint details</label>
                      <button
                        type="button"
                        className="text-button"
                        onClick={() => setComplaint("")}
                      >
                        Clear
                      </button>
                    </div>
                    <textarea
                      id="complaint-text"
                      value={complaint}
                      onChange={(event) => setComplaint(event.target.value)}
                      placeholder="Describe the problem, where it is happening, how long it has continued, and who is affected..."
                      rows={8}
                      maxLength={5000}
                    />
                    <div className="field-footer">
                      <span>
                        Include location and relevant details if known.
                      </span>
                      <span>{complaint.length}/5000</span>
                    </div>
                  </div>
                ) : (
                  <div className="field-group">
                    <div className="field-label-row">
                      <label>Complaint document or photo</label>
                      {image && (
                        <button
                          type="button"
                          className="text-button"
                          onClick={removeImage}
                        >
                          Remove
                        </button>
                      )}
                    </div>
                    <input
                      ref={fileInput}
                      className="file-input"
                      type="file"
                      accept="image/*"
                      onChange={handleImageChange}
                    />
                    {preview ? (
                      <div className="image-preview-card">
                        <img src={preview} alt="Complaint preview" />
                        <div className="image-file-name">
                          <span>▧ {image?.name}</span>
                          <button
                            type="button"
                            className="text-button danger-text"
                            onClick={removeImage}
                          >
                            Remove image
                          </button>
                        </div>
                      </div>
                    ) : (
                      <button
                        type="button"
                        className="upload-zone"
                        onClick={() => fileInput.current?.click()}
                        onDragOver={(event) => event.preventDefault()}
                        onDrop={(event) => {
                          event.preventDefault();
                          const file = event.dataTransfer.files?.[0];
                          if (file && fileInput.current) {
                            const transfer = new DataTransfer();
                            transfer.items.add(file);
                            fileInput.current.files = transfer.files;
                            handleImageChange({ target: fileInput.current });
                          }
                        }}
                      >
                        <span className="upload-icon">⇧</span>
                        <strong>Click to upload an image</strong>
                        <span>JPG, PNG, WEBP · Maximum 10 MB</span>
                      </button>
                    )}
                    <p className="field-hint">
                      Use a clear, readable photo for better results.
                    </p>
                  </div>
                )}

                <button
                  className="primary-button analyze-button"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="spinner" /> Analyzing complaint...
                    </>
                  ) : (
                    <>
                      ✦ &nbsp; Analyze with AI <span>↗</span>
                    </>
                  )}
                </button>
                <p className="security-note">
                  ⌑ &nbsp; AI results may need verification by the relevant
                  authority.
                </p>
                {error && <p role="alert" className="location-error">{error}</p>}
              </form>
              <aside className="case-side panel">
                <div className="street-diagram" aria-hidden="true"><i /></div>
                <h3>Location</h3><p>Share your current location to help find relevant local documents. Include the incident address in your complaint.</p>
                {location ? <p role="status">Current location added</p> :
                  <button className="secondary-button" onClick={getCurrentLocation} disabled={locationLoading}>{locationLoading ? "Locating…" : "Use current location"}</button>}
                {locationError && <p role="alert">{locationError}</p>}
              </aside>

            </section>
          )}
          {page === "result" && result && (
            <section className="assessment-layout">
              <section className="panel results-panel">
                <div className="panel-heading results-heading">
                  <div className="step-badge">02</div>
                  <div className="panel-title">
                    <h2>Analysis results</h2>
                    <p>
                      {result
                        ? "Review the AI-generated assessment."
                        : "Your results will appear here."}
                    </p>
                  </div>
                  {result && (
                    <span className="complete-pill">
                      <span>✓</span> Complete
                    </span>
                  )}
                </div>

                {!result ? (
                  <div className="empty-state">
                    <div className="empty-illustration">
                      <div className="empty-paper">
                        <span />
                        <span />
                        <span />
                      </div>
                      <span className="empty-search">⌕</span>
                    </div>
                    <h3>
                      {loading
                        ? "Understanding your complaint..."
                        : "Ready when you are"}
                    </h3>
                    <p>
                      Submit a complaint to identify the main issue, likely
                      department, urgency level and recommended next steps.
                    </p>
                    <div className="empty-points">
                      <span>● Main issue</span>
                      <span>● Department</span>
                      <span>● Urgency assessment</span>
                      <span>● Recommended action</span>
                    </div>
                  </div>
                ) : (
                  <div className="result-content">
                    <p>Complaint #{result.id} · {result.incident_location || "Incident location unspecified"}</p>
                    <button className="secondary-button" onClick={() => openPage("dashboard")}>View complaints</button>
                    <div className="identified-issue">
                      <div className="result-label">IDENTIFIED ISSUE</div>
                      <h3>{result.main_issue || "Issue not specified"}</h3>
                    </div>

                    <article className="result-card department-card">
                      <span className="result-card-icon teal">⌖</span>
                      <div>
                        <span className="result-label">
                          LIKELY RESPONSIBLE DEPARTMENT
                        </span>
                        <h3>{result.department || "Requires review"}</h3>
                      </div>
                    </article>

                    <article className={`urgency-card urgency-${urgency || 0}`}>
                      <div className="urgency-top">
                        <div>
                          <span className="result-label">
                            AI-ASSESSED URGENCY
                          </span>
                          <h3>{urgencyLabel}</h3>
                        </div>
                        <div className="urgency-score">
                          <strong>
                            {Number.isFinite(urgency) &&
                            urgency >= 1 &&
                            urgency <= 5
                              ? urgency
                              : "—"}
                          </strong>
                          <span>/ 5</span>
                        </div>
                      </div>
                      <div
                        className="urgency-scale"
                        aria-label={`Urgency ${urgency} out of 5`}
                      >
                        {[1, 2, 3, 4, 5].map((level) => (
                          <span
                            key={level}
                            className={level <= urgency ? "filled" : ""}
                          />
                        ))}
                      </div>
                      <p>
                        {result.urgency_reason ||
                          "No urgency explanation was returned."}
                      </p>
                    </article>

                    <article className="result-card recommendation-card">
                      <div className="recommendation-heading">
                        <span className="result-card-icon blue">↗</span>
                        <div>
                          <span className="result-label">
                            RECOMMENDED NEXT STEP
                          </span>
                          <h3>Suggested action</h3>
                        </div>
                      </div>
                      <p>
                        {result.recommended_action ||
                          "Review the complaint and determine the appropriate next action."}
                      </p>
                    </article>

                    <div className="result-disclaimer">
                      AI-generated assessment only. The department and urgency
                      are suggestions, not confirmation that an official
                      complaint has been filed.
                    </div>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() => { resetForm(); openPage("analyze"); }}
                    >
                      ＋ Analyze another complaint
                    </button>
                  </div>
                )}
              </section>
            </section>
          )}

          {["dashboard", "departments"].includes(page) && dashboardError && (
            <p role="alert">{dashboardError} <button className="secondary-button" onClick={fetchComplaints}>Retry</button></p>
          )}
          {["dashboard", "departments"].includes(page) && dashboardLoading && <p role="status">Loading complaints…</p>}
          {page === "departments" && (
            <section className="dashboard-page">
              <div className="section-intro"><h2>Suggested departments</h2><p>Related department suggestions are grouped by service. Select a group to review its complaints.</p></div>
              <div className="department-grid">
                {Array.from(groups).sort(([a], [b]) => a.localeCompare(b)).map(([name, group]) => (
                  <button className="panel department-link" key={name} onClick={() => {
                    setDepartmentFilter(name); setSearch(""); openPage("dashboard");
                  }}>
                    <span className="directory-monogram" aria-hidden="true">{name.slice(0, 1)}</span>
                    <strong>{name}</strong><span>{group.total} {group.total === 1 ? "complaint" : "complaints"} · {group.high} high or critical</span>
                    <span className="directory-action">View complaints</span>
                  </button>
                ))}
              </div>
              {!dashboardLoading && !dashboardError && !groups.size && <p>No departments identified yet.</p>}
            </section>
          )}
          {page === "dashboard" && (
            <section className="ticket-layout">
              <header className="section-intro"><h2>Reported complaints</h2><p>Find a report and review its assessment.</p></header>
              <aside className="panel ticket-summary"><h3>Summary</h3><dl>
                <dt>All complaints</dt><dd>{completedCount}</dd>
                <dt>High or critical</dt><dd>{highUrgencyCount}</dd>
                <dt>Department groups</dt><dd>{groups.size}</dd>
              </dl></aside>
              <section className="panel history-panel">
                <div className="panel-heading">
                  <div className="panel-title">
                    <h2>Complaint register</h2>
                    <p>
                      Search the register by issue, location, or reference number.
                    </p>
                  </div>
                  <button
                    className="secondary-button"
                    type="button"
                    onClick={() => openPage("analyze")}
                  >
                    + New analysis
                  </button>
                </div>

                <div className="portal-filters">
                  <input type="search" aria-label="Search complaints" placeholder="Search by ID, issue, department or location" value={search} onChange={event => setSearch(event.target.value)} />
                  {departmentFilter && <button className="secondary-button" onClick={() => setDepartmentFilter("")}>{departmentFilter} ×</button>}
                </div>
                {dashboardLoading || dashboardError ? null : complaints.length === 0 ? (
                  <div className="history-empty">
                    <span className="empty-history-icon">▤</span>
                    <h3>No analyses yet</h3>
                    <p>
                      Your saved complaints will appear here. All records are
                      stored in the database and remain available when you
                      return.
                    </p>
                    <button
                      className="primary-button"
                      type="button"
                      onClick={() => openPage("analyze")}
                    >
                      Analyze a complaint ↗
                    </button>
                  </div>
                ) : (
                  <div className="history-list">
                    {visibleComplaints.length === 0 && <p>No matching complaints.</p>}
                    {visibleComplaints.map((item) => (
                      <article className="history-row" key={item.id}>
                        <span className="history-document">▤</span>
                        <div className="history-details">
                          <strong>
                            #{item.id} · {item.main_issue || "Issue not specified"}
                          </strong>
                          <span>
                            {item.department || "Department not specified"} ·{" "}
                            {item.created_at}
                          </span>
                        </div>
                        <span
                          className={`history-urgency urgency-text-${item.urgency}`}
                        >
                          {item.urgency}/5 ·{" "}
                          {urgencyLabels[item.urgency] || "Unclassified"}
                        </span>
                        <button
                          type="button"
                          className="text-button"
                          onClick={() => {
                            setSelectedComplaint(item);
                            openPage("complaint-detail");
                          }}
                        >
                          View details
                        </button>
                        <button
                          type="button"
                          className="text-button delete-button"
                          onClick={() => deleteComplaint(item.id)}
                        >
                          Delete
                        </button>
                      </article>
                    ))}
                  </div>
                )}
              </section>
            </section>
          )}

          {page === "complaint-detail" && (
            <section className="dashboard-page complaint-detail-page">
              <button
                type="button"
                className="secondary-button"
                onClick={() => openPage("dashboard")}
              >
                ← Back to Dashboard
              </button>

              {selectedComplaint && (
                <>
                  <div className="section-intro">
                    <span className="eyebrow">
                      COMPLAINT #{selectedComplaint.id}
                    </span>
                    <h2>Complaint Details</h2>
                    <p>Review the complaint and its AI assessment.</p>
                  </div>

                  <section className="panel">
                    <span className="result-label">IDENTIFIED ISSUE</span>
                    <h2>{selectedComplaint.main_issue}</h2>
                    <p>Submitted: {selectedComplaint.created_at}</p>
                    <p>Incident location: {selectedComplaint.incident_location || "Unspecified"}</p>
                  </section>

                  <div className="detail-grid">
                    <section className="panel detail-section">
                      <span className="result-label">ORIGINAL COMPLAINT</span>
                      <h3>Citizen submission</h3>
                      <p>
                        {selectedComplaint.complaint_text ||
                          "This complaint was submitted as an image. The original image is not stored in the database."}
                      </p>
                    </section>

                    <section className="panel detail-section">
                      <span className="result-label">
                        RESPONSIBLE DEPARTMENT
                      </span>
                      <h3>{selectedComplaint.department}</h3>
                    </section>

                    <section className="panel detail-section">
                      <span className="result-label">URGENCY ASSESSMENT</span>
                      <h3>
                        {urgencyLabels[Number(selectedComplaint.urgency)]}
                      </h3>
                      <div className="detail-urgency-score">
                        {selectedComplaint.urgency}/5
                      </div>
                      <p>{selectedComplaint.urgency_number_indicates}</p>
                    </section>

                    <section className="panel detail-section">
                      <span className="result-label">URGENCY REASONING</span>
                      <h3>Why this urgency level?</h3>
                      <p>{selectedComplaint.urgency_reason}</p>
                    </section>

                    <section className="panel detail-section detail-recommendation">
                      <span className="result-label">RECOMMENDED ACTION</span>
                      <h3>Suggested next steps</h3>
                      <p>{selectedComplaint.recommended_action}</p>
                    </section>
                  </div>

                  <div className="result-disclaimer">
                    AI-generated assessment only. This does not confirm that an
                    official government complaint has been filed.
                  </div>
                </>
              )}
            </section>
          )}

          {page === "evaluation" && (
            <section className="evaluation-page" aria-labelledby="evaluation-title">
              <header className="section-intro">
                <h1 id="evaluation-title">Evaluation metrics</h1>
                <p>Pilot benchmark · <time dateTime="2026-11-29">29 November 2026</time></p>
                <p>Six document searches and four synthetic complaints were scored against reference answers.</p>
              </header>
              <div className="evaluation-grid">
                {[
                  ["Source-page retrieval (Hit@3)", "5 of 6 · 83.3%", "Five searches returned the designated PDF page among the first three passages."],
                  ["Suggested department match", "4 of 4 · 100%", "Each completed complaint matched an accepted name for its expected service department."],
                  ["Urgency mean absolute error", "0.75 points", "Across four complaints, urgency differed from the reference by an average of 0.75 on the 1–5 scale. Lower is better."],
                  ["Analysis completion", "4 of 4 · 100%", "All four text complaints completed the live pipeline and produced a structured assessment."]
                ].map(([name, score, description]) => (
                  <article className="panel evaluation-card" key={name}>
                    <h2>{name}</h2><strong>{score}</strong><p>{description}</p>
                  </article>
                ))}
              </div>
              <details className="panel evaluation-notes">
                <summary>How to interpret these results</summary>
                <p>These figures describe this benchmark run. Urgency labels are provisional, and a four-case sample is too small to estimate performance across all citizen complaints.</p>
                <p>The retrieval miss was a question about complaint submission channels in Punjab. Page 9 of the grievance policy was the reference page; it fell outside the first three results.</p>
              </details>
            </section>
          )}
          {page === "settings" && (
            <section className="preference-layout">
              <div className="section-intro">
                <span className="eyebrow">PREFERENCES</span>
                <h2>Settings</h2>
                <p>Choose the appearance that feels comfortable for you.</p>
              </div>
              <section className="panel preference-card"><h3>Appearance</h3><p>Select the color scheme for this browser.</p>
                <div className="appearance-options" aria-label="Color scheme">
                  {["light", "dark"].map(value => <button key={value} aria-pressed={theme === value} onClick={() => setTheme(value)}>{value === "light" ? "Light" : "Dark"}</button>)}
                </div>
              </section>
              <aside className="panel case-side"><h3>Department directory</h3><p>Browse suggested departments and their related complaints.</p>
                <button className="secondary-button" onClick={() => openPage("departments")}>View departments</button>
              </aside>
            </section>
          )}
        </div>
      </main>

      {showLocationModal && (
        <div className="location-modal-overlay">
          <div className="location-modal">
            <button
              type="button"
              className="modal-close"
              onClick={dismissLocationPrompt}
            >
              ×
            </button>
            <div className="modal-location-icon">
              <span>⌖</span>
            </div>
            <h2>Enable location access</h2>
            <p>
              To help identify the correct municipal authority responsible for
              your area, Civic Grievance Portal would like to access your location.
            </p>
            <div className="location-benefits">
              <div>✓ Identify your municipal jurisdiction</div>
              <div>✓ Help route complaints to the right authority</div>
              <div>✓ Provide more relevant local information</div>
            </div>
            <p className="location-optional">
              Your location is optional. You can continue without sharing it.
            </p>
            {locationError && <p className="location-error">{locationError}</p>}
            <button
              type="button"
              className="primary-button"
              onClick={getCurrentLocation}
              disabled={locationLoading}
            >
              {locationLoading ? "Getting location..." : "Allow location"}
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setLocationSkipped(true);
                dismissLocationPrompt();
              }}
            >
              Continue without location
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
