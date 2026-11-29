
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const menu = [
  "Dashboard",
  "Resume Upload",
  "Job Management",
  "Candidate Matching",
  "Fairness Report",
];

function getArray(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.jobs)) return data.jobs;
  if (Array.isArray(data?.resumes)) return data.resumes;
  if (Array.isArray(data?.candidates)) return data.candidates;
  if (Array.isArray(data?.results)) return data.results;
  if (Array.isArray(data?.ranked_candidates)) return data.ranked_candidates;
  return [];
}

function getCandidateName(candidate) {
  return (
    candidate.name ||
    candidate.candidate_name ||
    candidate.full_name ||
    "Unknown Candidate"
  );
}

function getCandidateScore(candidate) {
  return (
    candidate.score ??
    candidate.match_score ??
    candidate.overall_score ??
    candidate.final_score ??
    0
  );
}

function getCandidateSkills(candidate) {
  const skills = candidate.skills || candidate.matched_skills || [];
  return Array.isArray(skills) ? skills.join(", ") : skills;
}

function App() {
  const [active, setActive] = useState("Dashboard");

  const [jobs, setJobs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [fairness, setFairness] = useState(null);

  const [selectedJob, setSelectedJob] = useState("");
  const [selectedCandidate, setSelectedCandidate] = useState(null);

  const [file, setFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);

  const [jobForm, setJobForm] = useState({
    title: "",
    skills: "",
    experience_years: "",
    education: "MBBS",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API}${endpoint}`, options);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        data.detail || data.message || `Request failed: ${response.status}`
      );
    }

    return data;
  }

  async function loadData() {
    try {
      setError("");

      const [jobsData, resumesData] = await Promise.all([
        apiRequest("/jobs"),
        apiRequest("/resumes"),
      ]);

      const jobList = getArray(jobsData);
      const resumeList = getArray(resumesData);

      setJobs(jobList);
      setResumes(resumeList);

      if (jobList.length > 0 && !selectedJob) {
        setSelectedJob(
          jobList[0].job_id || jobList[0].id || jobList[0].title
        );
      }
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function runMatching(jobId = selectedJob) {
    if (!jobId) {
      setError("Please select a job first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setSelectedCandidate(null);

      const data = await apiRequest(
        `/match/${encodeURIComponent(jobId)}`
      );

      setCandidates(getArray(data));
      setMessage("Candidate matching results loaded successfully.");
    } catch (err) {
      setError(err.message);
      setCandidates([]);
    } finally {
      setLoading(false);
    }
  }

  async function viewCandidate(candidate) {
    const jobId = selectedJob;
    const candidateId = candidate.candidate_id || candidate.id;

    if (!jobId || !candidateId) {
      setSelectedCandidate(candidate);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const data = await apiRequest(
        `/match/${encodeURIComponent(jobId)}/${encodeURIComponent(candidateId)}`
      );

      setSelectedCandidate(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function uploadResume() {
    if (!file) {
      setError("Please select a PDF or DOCX file first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setUploadResult(null);

      const formData = new FormData();
      formData.append("file", file);

      const data = await apiRequest("/upload-resume", {
        method: "POST",
        body: formData,
      });

      setUploadResult(data.candidate || data);
      setMessage("Resume uploaded successfully!");

      setFile(null);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function addJob(e) {
    e.preventDefault();

    try {
      setLoading(true);
      setError("");
      setMessage("");

      const payload = {
        title: jobForm.title,
        skills: jobForm.skills
          .split(",")
          .map((skill) => skill.trim())
          .filter(Boolean),
        experience_years: Number(jobForm.experience_years),
        education: jobForm.education,
      };

      const data = await apiRequest("/jobs", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      setMessage(data.message || "Job created successfully!");

      setJobForm({
        title: "",
        skills: "",
        experience_years: "",
        education: "MBBS",
      });

      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadFairness(jobId = selectedJob) {
    if (!jobId) {
      setError("Please select a job first.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const data = await apiRequest(
        `/fairness/${encodeURIComponent(jobId)}`
      );

      setFairness(data);
    } catch (err) {
      setError(err.message);
      setFairness(null);
    } finally {
      setLoading(false);
    }
  }

  function getJobId(job) {
    return job.job_id || job.id || job.title;
  }

  function getJobTitle(job) {
    return job.title || job.job_title || job.job_id || "Untitled Job";
  }

  function getStatus(score) {
    const value = Number(score);

    if (value >= 70) return "Strong Match";
    if (value >= 50) return "Good Match";
    return "Other Match";
  }

  function getFairnessGroups() {
    if (!fairness?.fairness_reports) return [];

    const reports = fairness.fairness_reports;
    const groups = [];

    Object.entries(reports).forEach(([category, values]) => {
      Object.entries(values || {}).forEach(([name, stats]) => {
        groups.push({
          group:
            category === "gender"
              ? `Gender: ${name}`
              : `Maternity Leave: ${name === "true" ? "Yes" : "No"}`,
          ...stats,
        });
      });
    });

    return groups;
  }

  function getSelectionRate(group) {
    const value =
      group.selection_rate ??
      group.selection_rate_percent ??
      group.rate ??
      group.selected_rate ??
      0;

    return Number(value);
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          Hirrx<span>Match</span>
        </div>

        <p className="side-label">WORKSPACE</p>

        {menu.map((item, index) => (
          <button
            key={item}
            className={`nav-item ${active === item ? "active" : ""}`}
            onClick={() => {
              setActive(item);
              setError("");
              setMessage("");

              if (item === "Dashboard") loadData();

              if (item === "Candidate Matching") {
                setCandidates([]);
                setSelectedCandidate(null);
              }

              if (item === "Fairness Report") {
                setFairness(null);
              }
            }}
          >
            <span>{["⌂", "⇧", "▤", "♙", "◈"][index]}</span>
            {item}
          </button>
        ))}

        <div className="sidebar-bottom">
          <div className="avatar">HR</div>
          <div>
            <b>HR Admin</b>
            <small>Administrator</small>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">RECRUITMENT WORKSPACE</p>
            <h2>{active}</h2>
          </div>

          <div className="top-right">
            <span className="online-dot"></span>
            System Online
            <div className="profile">HR</div>
          </div>
        </header>

        {error && <div className="error-text">{error}</div>}
        {message && <div className="success-text">{message}</div>}

        {/* DASHBOARD */}
        {active === "Dashboard" && (
          <>
            <section className="welcome">
              <div>
                <p className="eyebrow">OVERVIEW</p>
                <h1>Welcome back, HR Admin 👋</h1>
                <p>
                  Manage recruitment smarter with AI-powered candidate matching.
                </p>
              </div>

              <button
                className="primary-btn"
                onClick={() => setActive("Resume Upload")}
              >
                + Upload Resume
              </button>
            </section>

            <section className="stats">
              <Stat
                title="Total Resumes"
                value={resumes.length}
                change="From backend"
                icon="▤"
              />

              <Stat
                title="Active Jobs"
                value={jobs.length}
                change="From backend"
                icon="▣"
              />

              <Stat
                title="Candidates Matched"
                value={candidates.length}
                change="Latest matching results"
                icon="♙"
              />

              <Stat
                title="Average Match Score"
                value={
                  candidates.length
                    ? (
                        candidates.reduce(
                          (sum, item) =>
                            sum + Number(getCandidateScore(item)),
                          0
                        ) / candidates.length
                      ).toFixed(1) + "%"
                    : "—"
                }
                change="Run matching to calculate"
                icon="◈"
              />
            </section>

            <section className="content-grid">
              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Recent Candidates</h3>
                    <p>Latest candidates from backend</p>
                  </div>

                  <button
                    className="text-btn"
                    onClick={() => setActive("Candidate Matching")}
                  >
                    View all →
                  </button>
                </div>

                {resumes.length === 0 ? (
                  <p className="muted">
                    No resumes found. Upload a resume to begin.
                  </p>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Candidate</th>
                          <th>Education</th>
                          <th>Experience</th>
                        </tr>
                      </thead>

                      <tbody>
                        {resumes.slice(0, 5).map((candidate, index) => (
                          <tr key={candidate.candidate_id || index}>
                            <td><b>{getCandidateName(candidate)}</b></td>
                            <td>{candidate.education || "—"}</td>
                            <td>{candidate.experience_years ?? "—"} years</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              <div className="panel">
                <h3>Recruitment Insights</h3>
                <p className="muted">Backend overview</p>

                <div className="insight">
                  <div className="insight-number">{resumes.length}</div>
                  <p>Total uploaded resumes</p>
                </div>

                <div className="insight-row">
                  <span>Available Jobs</span>
                  <b>{jobs.length}</b>
                </div>

                <div className="insight-row">
                  <span>Matched Candidates</span>
                  <b>{candidates.length}</b>
                </div>
              </div>
            </section>
          </>
        )}

        {/* RESUME UPLOAD */}
        {active === "Resume Upload" && (
          <section className="panel page-panel">
            <h3>Upload Candidate Resumes</h3>
            <p className="muted">
              Select a PDF or DOCX file to upload it to the backend.
            </p>

            <label className="upload-box">
              <div className="upload-icon">⇧</div>

              <h3>{file ? file.name : "Drop your resume here"}</h3>

              <p>Choose a PDF or DOCX file from your computer</p>

              <input
                type="file"
                accept=".pdf,.doc,.docx"
                onChange={(e) => {
                  setFile(e.target.files[0] || null);
                  setUploadResult(null);
                  setError("");
                  setMessage("");
                }}
              />

              <span className="primary-btn">Browse Files</span>
            </label>

            {file && (
              <button
                className="primary-btn"
                onClick={uploadResume}
                disabled={loading}
              >
                {loading ? "Uploading..." : "Upload Resume"}
              </button>
            )}

            {uploadResult && (
              <div className="panel result-panel">
                <h3>Extracted Candidate Details</h3>

                <div className="detail-row">
                  <b>Candidate ID:</b>
                  <span>{uploadResult.candidate_id || "—"}</span>
                </div>

                <div className="detail-row">
                  <b>Name:</b>
                  <span>{uploadResult.name || "—"}</span>
                </div>

                <div className="detail-row">
                  <b>Education:</b>
                  <span>{uploadResult.education || "—"}</span>
                </div>

                <div className="detail-row">
                  <b>Experience:</b>
                  <span>{uploadResult.experience_years ?? "—"} years</span>
                </div>

                <div className="detail-row">
                  <b>Skills:</b>
                  <span>{getCandidateSkills(uploadResult) || "—"}</span>
                </div>

                <div className="detail-row">
                  <b>Preferred Roles:</b>
                  <span>
                    {Array.isArray(uploadResult.preferred_roles)
                      ? uploadResult.preferred_roles.join(", ")
                      : uploadResult.preferred_roles || "—"}
                  </span>
                </div>
              </div>
            )}
          </section>
        )}

        {/* JOB MANAGEMENT */}
        {active === "Job Management" && (
          <section className="panel page-panel">
            <h3>Job Management</h3>
            <p className="muted">
              Create and view recruitment positions.
            </p>

            <form onSubmit={addJob} className="job-form">
              <h3>Add New Job</h3>

              <label>Job Title</label>
              <input
                type="text"
                placeholder="Example: Cardiologist"
                value={jobForm.title}
                onChange={(e) =>
                  setJobForm({ ...jobForm, title: e.target.value })
                }
                required
              />

              <label>Required Skills</label>
              <input
                type="text"
                placeholder="Cardiology, ECG, Patient Diagnosis"
                value={jobForm.skills}
                onChange={(e) =>
                  setJobForm({ ...jobForm, skills: e.target.value })
                }
                required
              />

              <label>Minimum Experience (Years)</label>
              <input
                type="number"
                min="0"
                value={jobForm.experience_years}
                onChange={(e) =>
                  setJobForm({
                    ...jobForm,
                    experience_years: e.target.value,
                  })
                }
                required
              />

              <label>Required Education</label>
              <select
                value={jobForm.education}
                onChange={(e) =>
                  setJobForm({ ...jobForm, education: e.target.value })
                }
              >
                <option value="MBBS">MBBS</option>
                <option value="MD">MD</option>
                <option value="MS">MS</option>
                <option value="DNB">DNB</option>
                <option value="BDS">BDS</option>
              </select>

              <button
                className="primary-btn"
                type="submit"
                disabled={loading}
              >
                {loading ? "Adding..." : "+ Add Job"}
              </button>
            </form>

            <h3>Available Jobs ({jobs.length})</h3>

            {jobs.length === 0 ? (
              <p className="muted">No jobs available.</p>
            ) : (
              jobs.map((job, index) => (
                <div className="job-row" key={getJobId(job) || index}>
                  <div>
                    <b>{getJobTitle(job)}</b>
                    <p className="muted">
                      Skills: {getCandidateSkills(job) || "Not specified"}
                    </p>
                    <p className="muted">
                      Experience: {job.experience_years ?? "—"} years
                    </p>
                  </div>
                  <span className="status">Available</span>
                </div>
              ))
            )}
          </section>
        )}

        {/* CANDIDATE MATCHING */}
        {active === "Candidate Matching" && (
          <section className="panel page-panel">
            <div className="panel-heading">
              <div>
                <h3>AI Candidate Matching</h3>
                <p className="muted">
                  Candidates ranked by job-related skills and qualifications.
                </p>
              </div>
            </div>

            <label>Select Job</label>

            <select
              value={selectedJob}
              onChange={(e) => {
                setSelectedJob(e.target.value);
                setCandidates([]);
                setSelectedCandidate(null);
              }}
            >
              <option value="">Select a job</option>

              {jobs.map((job, index) => (
                <option key={getJobId(job) || index} value={getJobId(job)}>
                  {getJobTitle(job)}
                </option>
              ))}
            </select>

            <button
              className="primary-btn"
              onClick={() => runMatching()}
              disabled={loading || !selectedJob}
            >
              {loading ? "Matching..." : "Run Matching"}
            </button>

            {candidates.length > 0 && (
              <>
                <h3>Ranked Candidates ({candidates.length})</h3>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Candidate</th>
                        <th>Match Score</th>
                        <th>Skills Score</th>
                        <th>Experience</th>
                        <th>Education</th>
                        <th>Status</th>
                        <th>Details</th>
                      </tr>
                    </thead>

                    <tbody>
                      {candidates.map((candidate, index) => {
                        const score = getCandidateScore(candidate);

                        return (
                          <tr
                            key={candidate.candidate_id || candidate.id || index}
                          >
                            <td>
                              <b>{getCandidateName(candidate)}</b>
                            </td>

                            <td><b>{score}%</b></td>

                            <td>
                              {candidate.skill_score ?? "—"}
                              {candidate.skill_score != null ? "%" : ""}
                            </td>

                            <td>
                              {candidate.experience_score ?? "—"}
                              {candidate.experience_score != null ? "%" : ""}
                            </td>

                            <td>
                              {candidate.education_score ?? "—"}
                              {candidate.education_score != null ? "%" : ""}
                            </td>

                            <td>
                              <span className="status">
                                {candidate.status || getStatus(score)}
                              </span>
                            </td>

                            <td>
                              <button
                                className="text-btn"
                                onClick={() => viewCandidate(candidate)}
                              >
                                View
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            )}

            {/* CANDIDATE DETAILS MODAL */}
            {selectedCandidate && (
              <div className="candidate-modal-overlay">
                <div className="panel result-panel candidate-modal">
                  <div className="panel-heading">
                    <h3>Candidate Details</h3>

                    <button
                      className="text-btn"
                      onClick={() => setSelectedCandidate(null)}
                    >
                      Close
                    </button>
                  </div>

                  <div className="detail-row">
                    <b>Name:</b>
                    <span>{getCandidateName(selectedCandidate)}</span>
                  </div>

                  <div className="detail-row">
                    <b>Candidate ID:</b>
                    <span>{selectedCandidate.candidate_id || "—"}</span>
                  </div>

                  <div className="detail-row">
                    <b>Match Score:</b>
                    <span>{getCandidateScore(selectedCandidate)}%</span>
                  </div>

                  <div className="detail-row">
                    <b>Skills:</b>
                    <span>
                      {getCandidateSkills(selectedCandidate) || "—"}
                    </span>
                  </div>

                  <div className="detail-row">
                    <b>Experience:</b>
                    <span>
                      {selectedCandidate.experience_years ?? "—"} years
                    </span>
                  </div>

                  <div className="detail-row">
                    <b>Education:</b>
                    <span>{selectedCandidate.education || "—"}</span>
                  </div>

                  <p>
                    {selectedCandidate.explanation ||
                      selectedCandidate.reason ||
                      selectedCandidate.match_explanation ||
                      ""}
                  </p>
                </div>
              </div>
            )}
          </section>
        )}

        {/* FAIRNESS REPORT */}
        {active === "Fairness Report" && (
          <section className="panel page-panel">
            <h3>Fairness & Bias Analysis</h3>
            <p className="muted">
              Review group selection rates from the backend.
            </p>

            <label>Select Job</label>

            <select
              value={selectedJob}
              onChange={(e) => {
                setSelectedJob(e.target.value);
                setFairness(null);
              }}
            >
              <option value="">Select a job</option>

              {jobs.map((job, index) => (
                <option key={getJobId(job) || index} value={getJobId(job)}>
                  {getJobTitle(job)}
                </option>
              ))}
            </select>

            <button
              className="primary-btn"
              onClick={() => loadFairness()}
              disabled={loading || !selectedJob}
            >
              {loading ? "Loading..." : "Generate Fairness Report"}
            </button>

            {fairness && (
              <div className="fairness-card">
                <h2>Fairness Overview</h2>
                <p>Backend selection-rate comparison</p>

                {getFairnessGroups().length === 0 ? (
                  <p className="muted">
                    No group selection-rate data found in the response.
                  </p>
                ) : (
                  getFairnessGroups().map((group, index) => {
                    const rate = getSelectionRate(group);

                    return (
                      <div key={group.group || group.name || index}>
                        <div className="insight-row">
                          <span>{group.group || group.name || "Group"}</span>
                          <b>{rate}%</b>
                        </div>

                        <div className="progress">
                          <span
                            style={{
                              width: `${Math.min(Math.max(rate, 0), 100)}%`,
                            }}
                          />
                        </div>

                        <p className="muted">
                          Total: {group.total ?? group.total_candidates ?? "—"}
                          {" · "}
                          Selected: {group.selected ?? group.selected_candidates ?? "—"}
                        </p>
                      </div>
                    );
                  })
                )}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}

function Stat({ title, value, change, icon }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        <span className="stat-icon">{icon}</span>
      </div>
      <h2>{value}</h2>
      <p>{change}</p>
    </div>
  );
}

export default App;
