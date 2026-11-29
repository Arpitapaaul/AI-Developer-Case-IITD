
import { useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

const suggestions = [
  "What is the tuition fee at Sunrise Medical College?",
  "Sunrise Medical College ki tuition fees kitni hai?",
  "Sunrise Medical College er tuition fee koto?",
  "Sunrise Medical College की फीस कितनी है?",
  "Which documents are required during verification?",
];

function App() {
  const [question, setQuestion] = useState("");
  const [year, setYear] = useState("2026-27");
  const [answer, setAnswer] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const askQuestion = async (e, selectedQuestion) => {
    if (e) e.preventDefault();

    const finalQuestion = (selectedQuestion || question).trim();

    if (!finalQuestion || loading) return;

    setQuestion(finalQuestion);
    setLoading(true);
    setError("");
    setAnswer(null);
    setFeedback("");

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: finalQuestion,
          year: year,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Something went wrong. Please try again."
        );
      }

      if (data.status === "error") {
        throw new Error(data.answer || "Unable to generate an answer.");
      }

      setAnswer(data);

    } catch (err) {
      setError(
        err.message ||
          "Unable to connect. Please check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  };

  const getAnswerText = () => {
    if (!answer) return "";

    if (typeof answer.answer === "string") return answer.answer;
    if (typeof answer.response === "string") return answer.response;
    if (typeof answer.message === "string") return answer.message;

    return "No answer was returned.";
  };

  const getCitations = () => {
    if (!answer) return [];

    const rawCitations =
      answer.citations || answer.citation || [];

    const citationList = Array.isArray(rawCitations)
      ? rawCitations
      : [rawCitations];

    return citationList.filter(Boolean).map((item) => {
      if (typeof item === "string") {
        try {
          return JSON.parse(item);
        } catch {
          return { title: item };
        }
      }

      return item;
    });
  };

  const copyAnswer = async () => {
    try {
      await navigator.clipboard.writeText(getAnswerText());
      setFeedback("copied");
    } catch {
      setFeedback("copy-error");
    }
  };

  return (
    <div className="app">

      {/* Navbar */}
      <header className="navbar">
        <div className="brand">
          <div className="brand-icon">N</div>

          <div>
            <h2>NEET.info</h2>
            <span>Counsellor Assist</span>
          </div>
        </div>

        <div className="status">
          <span className="status-dot"></span>
          AI Counselling Assistant
        </div>
      </header>

      <main className="main-container">

        {/* Welcome Section */}
        <section className="welcome">
          <div className="welcome-icon">✦</div>

          <p className="eyebrow">
            YOUR MEDICAL COUNSELLING GUIDE
          </p>

          <h1>
            NEET Counselling, <span>Made Simple.</span>
          </h1>

          <p className="subtitle">
            Get reliable answers about college fees, service bonds
            and counselling rules, backed by supporting documents.
          </p>
        </section>

        {/* Question Card */}
        <section className="chat-card">

          <div className="card-heading">
            <div>
              <h2>Ask your question</h2>
              <p>What would you like to know today?</p>
            </div>

            <span className="ai-label">
              ✦ AI ASSISTANT
            </span>
          </div>

          {/* Language Support */}
          <div className="language-info">
            <span className="language-icon">🌐</span>

            <div>
              <strong>Multilingual Support</strong>
              <p>
                English, Hindi, Bengali and Odia.
                Roman Hindi and Bengali are also supported.
                Language is detected automatically.
              </p>
            </div>
          </div>

          <form onSubmit={(e) => askQuestion(e)}>

            <label htmlFor="year">
              Counselling academic year
            </label>

            <select
              id="year"
              value={year}
              onChange={(e) => setYear(e.target.value)}
            >
              <option value="2025-26">2025–26</option>
              <option value="2026-27">2026–27</option>
            </select>

            <label htmlFor="question">
              Your question
            </label>

            <textarea
              id="question"
              placeholder="Ask in English, Hindi, Bengali, Odia or Roman script..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              rows={4}
              disabled={loading}
            />

            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="ask-button"
            >
              {loading
                ? "Finding your answer..."
                : "Ask Assistant →"}
            </button>

          </form>

          {/* Suggested Questions */}
          <div className="suggestions">
            <p>Try asking</p>

            <div className="suggestion-list">
              {suggestions.map((item) => (
                <button
                  className="suggestion"
                  key={item}
                  type="button"
                  disabled={loading}
                  onClick={() => askQuestion(null, item)}
                >
                  {item} ↗
                </button>
              ))}
            </div>
          </div>

        </section>

        {/* Loading Animation */}
        {loading && (
          <div className="result-card loading-card">
            <div className="loader"></div>

            <p>
              Searching counselling documents for your answer...
            </p>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="error-card">
            <h3>Connection Error</h3>
            <p>{error}</p>
          </div>
        )}

        {/* Answer Section */}
        {answer && (
          <section className="result-card answer-entrance">

            {/* Original Question */}
            <div className="question-display">
              <span>YOUR QUESTION</span>
              <p>{answer.question || question}</p>
            </div>

            {/* Answer Header */}
            <div className="result-header">

              <span className="result-icon">✓</span>

              <div>
                <h2>Answer</h2>
                <p>
                  Based on available counselling documents
                </p>
              </div>

            </div>

            {/* Answer Text */}
            <div className="answer-box">
              <p className="answer-text">
                {getAnswerText()}
              </p>
            </div>

            {/* Answer Actions */}
            <div className="answer-actions">

              <button
                type="button"
                onClick={copyAnswer}
              >
                📋 Copy Answer
              </button>

              <button
                type="button"
                onClick={() => setFeedback("helpful")}
              >
                👍 Helpful
              </button>

              <button
                type="button"
                onClick={() => setFeedback("not-helpful")}
              >
                👎 Not Helpful
              </button>

            </div>

            {feedback && (
              <p className="feedback-message">
                {feedback === "copied"
                  ? "Answer copied successfully!"
                  : feedback === "copy-error"
                  ? "Unable to copy answer."
                  : "Thank you for your feedback!"}
              </p>
            )}

            {/* Citations */}
            {getCitations().length > 0 && (
              <div className="citation-section">

                <h3>📄 Supporting Documents</h3>

                {getCitations().map((citation, index) => (

                  <div
                    className="citation-card"
                    key={index}
                    style={{
                      animationDelay: `${index * 120}ms`,
                    }}
                  >

                    <div className="citation-top">

                      <span className="document-icon">
                        📄
                      </span>

                      <strong>
                        {citation.title ||
                          citation.filename ||
                          "Counselling Document"}
                      </strong>

                      <span className="verified-label">
                        Source
                      </span>

                    </div>

                    <div className="citation-details">

                      <span>College</span>
                      <strong>
                        {citation.college || "Not specified"}
                      </strong>

                      <span>Academic Year</span>
                      <strong>
                        {citation.year || "Not specified"}
                      </strong>

                      <span>Document ID</span>
                      <strong>
                        {citation.document_id ||
                          citation.id ||
                          "N/A"}
                      </strong>

                    </div>

                  </div>

                ))}

              </div>
            )}

          </section>
        )}

        {/* Footer */}
        <footer>
          <p>NEET.info Counsellor Assist</p>

          <span>
            Answers grounded in available counselling documents.
          </span>
        </footer>

      </main>
    </div>
  );
}

export default App;
