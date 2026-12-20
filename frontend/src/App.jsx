
import { useState, useEffect } from "react";
import {
  Plane,
  MapPin,
  Sparkles,
  LoaderCircle,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API = import.meta.env.VITE_API_BASE_URL || "";

// Reusable result section
function Section({ title, children }) {
  if (!children) return null;

  return (
    <section className="result-section">
      <h3>{title}</h3>
      <div className="markdown">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {String(children)}
        </ReactMarkdown>
      </div>
    </section>
  );
}

export default function App() {
  // Travel planner state
  const [userId, setUserId] = useState("demo_user");
  const [query, setQuery] = useState("");
  const [threadId, setThreadId] = useState("");
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Environment variables debug state
  const [envData, setEnvData] = useState({});
  const [envStatus, setEnvStatus] = useState("loading");
  const [envError, setEnvError] = useState("");

  // Fetch backend environment variables
  async function fetchEnvironment() {
    try {
      setEnvStatus("loading");
      setEnvError("");

      const response = await fetch(`${API}/api/v1/debug/env`);

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          data.detail || `Request failed (${response.status})`
        );
      }

      setEnvData(data.environment_variables || {});
      setEnvStatus("success");
    } catch (e) {
      setEnvError(e.message);
      setEnvStatus("error");
    }
  }

  // Load environment variables when application opens
  useEffect(() => {
    fetchEnvironment();
  }, []);

  // Common API request function
  async function request(path, body) {
    const response = await fetch(`${API}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        data.detail || `Request failed (${response.status})`
      );
    }

    return data;
  }

  // Create travel plan
  async function createPlan(event) {
    event.preventDefault();

    if (!query.trim()) return;

    setStatus("loading");
    setError("");
    setResult(null);

    try {
      const data = await request("/api/v1/travel/draft", {
        user_id: userId,
        thread_id: threadId || null,
        query,
      });

      setThreadId(data.thread_id);
      setResult(data.result);
      setStatus(data.status);
    } catch (e) {
      setError(e.message);
      setStatus("error");
    }
  }

  // Submit travel plan approval or revision request
  async function submitApproval(approved) {
    setStatus("loading");
    setError("");

    try {
      const data = await request("/api/v1/travel/approve", {
        thread_id: threadId,
        approved,
        feedback,
      });

      setResult(data.result);
      setStatus(data.status);
    } catch (e) {
      setError(e.message);
      setStatus("error");
    }
  }

  const draft =
    result?.__interrupt__?.[0]?.value?.draft_itinerary ||
    result?.itinerary;

  return (
    <main className="shell">

      {/* Application Header */}
      <header className="topbar">
        <div className="brand">
          <span className="brand-icon">
            <Plane size={21} />
          </span>
          <span>
            Waypoint <b>AI</b>
          </span>
        </div>

        <span className="status-pill">
          <span />
          Multi-agent travel planner
        </span>
      </header>

      {/* Backend Environment Variables Debug Section */}
      <section className="panel">
        <div className="panel-heading">
          <div>
            <span className="step">SYSTEM DEBUG</span>
            <h2>Backend Environment Variables</h2>
          </div>

          <button
            type="button"
            className="secondary"
            onClick={fetchEnvironment}
            disabled={envStatus === "loading"}
          >
            {envStatus === "loading" ? (
              <>
                <LoaderCircle className="spin" size={15} />
                Loading...
              </>
            ) : (
              "Refresh"
            )}
          </button>
        </div>

        {envStatus === "loading" && (
          <p>Loading backend environment variables...</p>
        )}

        {envStatus === "error" && (
          <div className="error">
            <AlertCircle size={16} />
            {envError}
          </div>
        )}

        {envStatus === "success" && (
          <>
            <p>
              Total environment variables:{" "}
              <strong>{Object.keys(envData).length}</strong>
            </p>

            {Object.entries(envData).map(([key, value]) => (
              <div key={key}>
                <strong>{key}: </strong>
                <code>{String(value)}</code>
              </div>
            ))}
          </>
        )}
      </section>

      {/* Hero Section */}
      <div className="hero">
        <div className="eyebrow">
          <Sparkles size={15} />
          YOUR NEXT JOURNEY STARTS HERE
        </div>

        <h1>
          Plan a trip worth
          <br />
          <em>remembering.</em>
        </h1>

        <p>
          Tell us where you want to go. Your specialist AI agents
          will coordinate the details.
        </p>
      </div>

      {/* Main Application Layout */}
      <div className="layout">

        {/* Travel Request Form */}
        <form className="planner panel" onSubmit={createPlan}>
          <div className="panel-heading">
            <div>
              <span className="step">01 / YOUR TRIP</span>
              <h2>Where to next?</h2>
            </div>
            <MapPin size={21} />
          </div>

          <label>Your travel request</label>

          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Plan a 7-day Japan trip from Bangalore under ₹2 lakh. I prefer budget hotels and local food..."
            rows={7}
          />

          <label>Session user ID</label>

          <input
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
          />

          <button
            className="primary"
            disabled={status === "loading" || !query.trim()}
          >
            {status === "loading" ? (
              <>
                <LoaderCircle className="spin" size={17} />
                Working on your trip…
              </>
            ) : (
              <>
                Create draft plan <span>→</span>
              </>
            )}
          </button>

          {threadId && (
            <small className="thread">
              Conversation: {threadId}
            </small>
          )}

          {error && (
            <div className="error">
              <AlertCircle size={16} />
              {error}
            </div>
          )}
        </form>

        {/* Travel Results */}
        <div className="results">

          {!result && (
            <div className="empty panel">
              <div className="empty-icon">
                <Plane size={27} />
              </div>

              <h2>Your itinerary will appear here</h2>

              <p>
                Flights, stays, weather, budget and a day-by-day plan
                — brought together in one place.
              </p>
            </div>
          )}

          {result && (
            <>
              {result.supervisor_reasoning && (
                <div className="panel summary">
                  <span className="step">TRIP STRATEGY</span>

                  <p>{result.supervisor_reasoning}</p>

                  <small>
                    Specialists:{" "}
                    {(result.selected_agents || []).join(" · ")}
                  </small>
                </div>
              )}

              <div className="panel">
                <span className="step">02 / RESEARCH</span>
                <h2>Travel intelligence</h2>

                <Section
                  title="Flights"
                  children={result.flight_results}
                />

                <Section
                  title="Hotels"
                  children={result.hotel_results}
                />

                <Section
                  title="Weather"
                  children={result.weather_results}
                />

                <Section
                  title="Budget"
                  children={result.budget_results}
                />
              </div>

              {draft && (
                <div className="panel">
                  <span className="step">
                    03 / DRAFT ITINERARY
                  </span>

                  <h2>Review your journey</h2>

                  <Section
                    title="Proposed itinerary"
                    children={draft}
                  />
                </div>
              )}

              {status === "awaiting_approval" && (
                <div className="panel approval">
                  <span className="step">
                    04 / YOUR DECISION
                  </span>

                  <h2>Ready for your review</h2>

                  <p>
                    Would you like to approve this draft itinerary?
                  </p>

                  <textarea
                    value={feedback}
                    onChange={(e) => setFeedback(e.target.value)}
                    placeholder="Optional feedback if you want changes…"
                    rows={3}
                  />

                  <div className="actions">
                    <button
                      type="button"
                      className="secondary"
                      disabled={status === "loading"}
                      onClick={() => submitApproval(false)}
                    >
                      Request revisions
                    </button>

                    <button
                      type="button"
                      className="primary compact"
                      disabled={status === "loading"}
                      onClick={() => submitApproval(true)}
                    >
                      Approve itinerary
                      <CheckCircle2 size={16} />
                    </button>
                  </div>
                </div>
              )}

              {result.final_response && (
                <div className="panel final">
                  <span className="step">FINAL TRAVEL PLAN</span>

                  <h2>Your journey, mapped out.</h2>

                  <Section
                    title="Confirmed plan"
                    children={result.final_response}
                  />
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer>
        WAYPOINT AI
        <span>Thoughtful journeys, intelligently planned.</span>
      </footer>

    </main>
  );
}
