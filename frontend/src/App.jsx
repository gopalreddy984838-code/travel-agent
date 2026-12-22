
import { useState } from "react";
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

// Reusable Markdown section
function Section({ title, children }) {
  if (children === null || children === undefined || children === "") {
    return null;
  }

  return (
    <section className="result-section">
      <h3>{title}</h3>

      <div className="markdown">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {typeof children === "string"
            ? children.trim()
            : JSON.stringify(children, null, 2)}
        </ReactMarkdown>
      </div>
    </section>
  );
}

// Dedicated hotel information display
function HotelSection({ hotels }) {
  if (!hotels) return null;

  let hotelList = hotels;

  // Parse JSON string if the API returns a string
  if (typeof hotelList === "string") {
    try {
      hotelList = JSON.parse(hotelList);
    } catch {
      return <Section title="Hotels" children={hotels} />;
    }
  }

  // Handle different API response structures
  if (!Array.isArray(hotelList)) {
    hotelList =
      hotelList.hotels ||
      hotelList.results ||
      hotelList.data ||
      hotelList.recommendations ||
      [];
  }

  if (!Array.isArray(hotelList) || hotelList.length === 0) {
    return <Section title="Hotels" children={hotels} />;
  }

  return (
    <section className="result-section">
      <h3>Recommended Hotels</h3>

      <div style={{ display: "grid", gap: "12px" }}>
        {hotelList.map((hotel, index) => {
          const name =
            hotel.name ||
            hotel.hotel_name ||
            hotel.title ||
            `Hotel ${index + 1}`;

          const location =
            hotel.location ||
            hotel.address ||
            hotel.city ||
            "Location not provided";

          const price =
            hotel.price_per_night ??
            hotel.price ??
            hotel.nightly_rate ??
            hotel.rate;

          const rating =
            hotel.rating ??
            hotel.stars ??
            hotel.review_score;

          const description =
            hotel.description ||
            hotel.summary ||
            hotel.details;

          const bookingUrl =
            hotel.booking_url ||
            hotel.url ||
            hotel.link;

          const amenities =
            hotel.amenities ||
            hotel.facilities ||
            [];

          return (
            <div
              key={hotel.id || hotel.hotel_id || index}
              style={{
                border: "1px solid #e5eae1",
                borderRadius: "10px",
                padding: "15px",
                background: "#fafbf9",
              }}
            >
              <h4
                style={{
                  margin: "0 0 10px",
                  color: "#344b35",
                  fontSize: "15px",
                }}
              >
                {index + 1}. {name}
              </h4>

              <p>
                <strong>Location:</strong> {location}
              </p>

              {price !== undefined && (
                <p>
                  <strong>Price:</strong> {price}
                </p>
              )}

              {rating !== undefined && (
                <p>
                  <strong>Rating:</strong> ⭐ {rating}
                </p>
              )}

              {description && (
                <p>{description}</p>
              )}

              {Array.isArray(amenities) && amenities.length > 0 && (
                <p>
                  <strong>Amenities:</strong>{" "}
                  {amenities.join(", ")}
                </p>
              )}

              {typeof bookingUrl === "string" &&
                /^https?:\/\//i.test(bookingUrl) && (
                  <a
                    href={bookingUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      display: "inline-block",
                      marginTop: "8px",
                      color: "#426d49",
                      fontSize: "12px",
                      fontWeight: "600",
                    }}
                  >
                    View Hotel / Booking →
                  </a>
                )}
            </div>
          );
        })}
      </div>
    </section>
  );
}

export default function App() {
  const [userId, setUserId] = useState("demo_user");
  const [query, setQuery] = useState("");
  const [threadId, setThreadId] = useState("");
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // API request handler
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

  // Create travel draft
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

  // Approve or request revisions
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

      {/* Header */}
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

      {/* Hero */}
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

      <div className="layout">

        {/* Travel request form */}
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

        {/* Results */}
        <div className="results">

          {!result && (
            <div className="empty panel">
              <div className="empty-icon">
                <Plane size={27} />
              </div>

              <h2>Your itinerary will appear here</h2>

              <p>
                Flights, stays, weather, budget and a day-by-day
                plan — brought together in one place.
              </p>
            </div>
          )}

          {result && (
            <>

              {/* Trip strategy */}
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

              {/* Research information */}
              <div className="panel">
                <span className="step">02 / RESEARCH</span>
                <h2>Travel intelligence</h2>

                <Section
                  title="Flights"
                  children={result.flight_results}
                />

                {/* Dedicated hotel cards */}
                <HotelSection hotels={result.hotel_results} />

                <Section
                  title="Weather"
                  children={result.weather_results}
                />

                <Section
                  title="Budget"
                  children={result.budget_results}
                />
              </div>

              {/* Draft itinerary */}
              {draft && (
                <div className="panel">
                  <span className="step">03 / DRAFT ITINERARY</span>
                  <h2>Review your journey</h2>

                  <Section
                    title="Proposed itinerary"
                    children={draft}
                  />
                </div>
              )}

              {/* Approval */}
              {status === "awaiting_approval" && (
                <div className="panel approval">
                  <span className="step">04 / YOUR DECISION</span>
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

              {/* Final response */}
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
        <span>
          Thoughtful journeys, intelligently planned.
        </span>
      </footer>

    </main>
  );
}
