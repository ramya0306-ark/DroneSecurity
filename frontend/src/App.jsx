
import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BatteryCharging,
  Clock3,
  Crosshair,
  Database,
  LoaderCircle,
  MapPin,
  Play,
  Search,
  ShieldCheck,
  Sparkles,
  Video,
  Wifi,
  WifiOff
} from "lucide-react";

import "./App.css";

// --------------------------------------------------
// API CONFIGURATION
// --------------------------------------------------

const API =
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8000";

const api = axios.create({
  baseURL: API,
  timeout: 60000
});

// --------------------------------------------------
// HELPER FUNCTIONS
// --------------------------------------------------

const fmtTime = (value) => {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit"
      });
};

// --------------------------------------------------
// MAIN APP
// --------------------------------------------------

function App() {
  const [telemetry, setTelemetry] = useState(null);
  const [frame, setFrame] = useState(null);
  const [alerts, setAlerts] = useState([]);

  const [connected, setConnected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [running, setRunning] = useState(true);

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searchBusy, setSearchBusy] = useState(false);

  const [summary, setSummary] = useState(null);

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);

  const [notice, setNotice] = useState("");

  const tickLock = useRef(false);

  // --------------------------------------------------
  // PROCESS DRONE SCAN
  // --------------------------------------------------

  const processTick = useCallback(async () => {
    if (tickLock.current) return;

    tickLock.current = true;
    setBusy(true);

    try {
      const { data } = await api.post("/process-tick");

      setTelemetry(data.telemetry || null);
      setFrame(data.frame || null);
      setConnected(true);

      const incoming =
        data.alerts ||
        (data.is_alert
          ? [
              {
                category: "Security event",
                severity: data.severity || "medium",
                reason: data.analysis
              }
            ]
          : []);

      if (incoming.length) {
        setAlerts((prev) =>
          [
            ...incoming.map((item) => ({
              ...item,
              id: `${data.frame?.frame_id || Date.now()}-${item.category}`,
              time:
                data.frame?.timestamp ||
                data.telemetry?.timestamp,
              frame: data.frame?.frame_id
            })),
            ...prev
          ].slice(0, 30)
        );
      }

      setNotice("");

    } catch (error) {
      console.error("Scan request failed:", error);

      // Check backend health separately
      try {
        const { data } = await api.get("/status");

        setTelemetry(data);
        setConnected(true);

        setNotice(
          "Backend is online, but scan processing failed. Check the backend terminal."
        );

      } catch (statusError) {
        console.error(
          "Backend status check failed:",
          statusError
        );

        setConnected(false);

        setNotice(
          "Backend connection unavailable. Check that the backend is running on port 8000."
        );
      }

    } finally {
      setBusy(false);
      tickLock.current = false;
    }
  }, []);

  // --------------------------------------------------
  // AUTOMATIC MONITORING
  // --------------------------------------------------

  useEffect(() => {
    processTick();

    if (!running) return undefined;

    const timer = window.setInterval(
      processTick,
      15000
    );

    return () => window.clearInterval(timer);
  }, [processTick, running]);

  // --------------------------------------------------
  // SEARCH FRAME HISTORY
  // --------------------------------------------------

  const runSearch = async (event) => {
    event?.preventDefault();

    if (!query.trim()) return;

    setSearchBusy(true);

    try {
      const { data } = await api.get("/search", {
        params: {
          query: query.trim()
        }
      });

      const docs =
        data?.results?.documents?.[0] || [];

      const metas =
        data?.results?.metadatas?.[0] || [];

      setResults(
        docs.map((description, i) => ({
          description,
          metadata: metas[i] || {}
        }))
      );

    } catch (error) {
      console.error("Search failed:", error);

      setNotice(
        "Search failed. Check that the backend and vector index are available."
      );

    } finally {
      setSearchBusy(false);
    }
  };

  // --------------------------------------------------
  // LOAD EVENT SUMMARY
  // --------------------------------------------------

  const loadSummary = async () => {
    try {
      const { data } = await api.get("/summary");

      setSummary(data);

    } catch (error) {
      console.error("Summary request failed:", error);

      setNotice(
        "Could not create the event summary."
      );
    }
  };

  // --------------------------------------------------
  // ASK ABOUT EVENT HISTORY
  // --------------------------------------------------

  const askAgent = async (event) => {
    event.preventDefault();

    if (!question.trim()) return;

    try {
      const { data } = await api.get("/ask", {
        params: {
          question: question.trim()
        }
      });

      setAnswer(data);

    } catch (error) {
      console.error("Follow-up query failed:", error);

      setNotice(
        "Follow-up query failed. Check backend availability."
      );
    }
  };

  // --------------------------------------------------
  // DASHBOARD VALUES
  // --------------------------------------------------

  const battery = Number(
    telemetry?.battery ?? 0
  );

  const alertCount = alerts.length;

  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <div className="app-shell">

      {/* HEADER */}

      <header className="topbar">

        <a
          className="brand"
          href="#"
          aria-label="Aerial watch home"
        >
          <span className="brand-mark">
            <Crosshair
              size={21}
              strokeWidth={1.8}
            />
          </span>

          <span>
            <strong>Aerial Watch</strong>
            <small>PROPERTY INTELLIGENCE</small>
          </span>
        </a>

        <div className="topbar-right">

          <span
            className={`connection ${
              connected ? "online" : "offline"
            }`}
          >
            {connected ? (
              <Wifi size={15} />
            ) : (
              <WifiOff size={15} />
            )}

            {connected
              ? "System connected"
              : "Disconnected"}
          </span>

          <button
            className="button button-dark"
            onClick={processTick}
            disabled={busy}
          >
            {busy ? (
              <LoaderCircle
                className="spin"
                size={15}
              />
            ) : (
              <Play size={15} />
            )}

            Run scan
          </button>

        </div>
      </header>

      {/* MAIN CONTENT */}

      <main className="page">

        {/* INTRO */}

        <section className="intro">

          <div>
            <div className="eyebrow">
              <span className="live-dot" />
              LIVE MONITORING
            </div>

            <h1>Security overview</h1>

            <p>
              One clear view of the drone, observed
              activity and property events.
            </p>
          </div>

          <div className="session">
            <Clock3 size={15} />

            <span>Last frame</span>

            <b>
              {fmtTime(frame?.timestamp)}
            </b>
          </div>

        </section>

        {/* NOTIFICATION */}

        {notice && (
          <div
            className="notice"
            role="status"
          >
            {notice}

            <button
              onClick={() => setNotice("")}
            >
              Dismiss
            </button>
          </div>
        )}

        {/* TELEMETRY */}

        <section
          className="metrics"
          aria-label="Drone telemetry"
        >

          <Metric
            icon={<Activity />}
            label="Flight altitude"
            value={
              telemetry
                ? `${telemetry.altitude} m`
                : "—"
            }
            sub="Above ground level"
          />

          <Metric
            icon={<BatteryCharging />}
            label="Battery level"
            value={
              telemetry
                ? `${battery}%`
                : "—"
            }
            sub={
              battery < 25
                ? "Low power"
                : "Power stable"
            }
            tone={
              battery < 25
                ? "warning"
                : ""
            }
          />

          <Metric
            icon={<MapPin />}
            label="Position"
            value={
              telemetry?.position
                ? `${Number(
                    telemetry.position.lat
                  ).toFixed(4)}, ${Number(
                    telemetry.position.lng
                  ).toFixed(4)}`
                : "—"
            }
            sub="Simulated GPS"
          />

          <Metric
            icon={<ShieldCheck />}
            label="Events flagged"
            value={alertCount
              .toString()
              .padStart(2, "0")}
            sub="Current session"
            tone={
              alertCount
                ? "alert"
                : ""
            }
          />

        </section>

        {/* MAIN GRID */}

        <section className="main-grid">

          <div className="column">

            {/* LATEST FRAME */}

            <article className="panel frame-panel">

              <div className="panel-heading">

                <div>
                  <span className="section-kicker">
                    01 / OBSERVATION
                  </span>

                  <h2>Latest frame</h2>
                </div>

                <span className="tag">
                  <Video size={13} />
                  SIMULATED FEED
                </span>

              </div>

              <div className="frame-visual">

                <div className="frame-corners">
                  <span />
                  <span />
                  <span />
                  <span />
                </div>

                <div className="frame-center">

                  <Crosshair
                    size={30}
                    strokeWidth={1}
                  />

                  <span>
                    FRAME {frame?.frame_id || "—"}
                  </span>

                </div>

                <div className="frame-meta">
                  <span>
                    PROPERTY / GATE ZONE
                  </span>

                  <span>
                    {fmtTime(frame?.timestamp)}
                  </span>
                </div>

              </div>

              <div className="observation">

                <div className="observation-icon">
                  <Sparkles size={16} />
                </div>

                <div>
                  <label>
                    FRAME DESCRIPTION
                  </label>

                  <p>
                    {frame?.description ||
                      "Waiting for the first observation…"}
                  </p>
                </div>

              </div>

            </article>

            {/* FRAME INDEX */}

            <article className="panel">

              <div className="panel-heading">

                <div>
                  <span className="section-kicker">
                    02 / MEMORY
                  </span>

                  <h2>Frame index</h2>
                </div>

                <button
                  className="text-button"
                  onClick={loadSummary}
                >
                  <Database size={14} />
                  Summarize
                </button>

              </div>

              <form
                className="search-form"
                onSubmit={runSearch}
              >
                <Search size={17} />

                <input
                  value={query}
                  onChange={(e) =>
                    setQuery(e.target.value)
                  }
                  placeholder="Search objects, activity or location…"
                  aria-label="Search indexed frames"
                />

                <button
                  type="submit"
                  disabled={searchBusy}
                >
                  {searchBusy
                    ? "Searching"
                    : "Search"}
                </button>

              </form>

              {results.length > 0 ? (

                <div className="result-list">

                  {results.map((item, i) => (

                    <div
                      className="result"
                      key={`${i}-${item.description}`}
                    >

                      <span className="result-number">
                        {String(i + 1).padStart(2, "0")}
                      </span>

                      <p>{item.description}</p>

                      <small>
                        {item.metadata.frame_id ||
                          item.metadata.timestamp ||
                          "Indexed observation"}
                      </small>

                    </div>

                  ))}

                </div>

              ) : (

                <p className="empty-hint">
                  Search the stored observations
                  to revisit past activity.
                </p>

              )}

              {summary && (

                <div className="summary-box">

                  <b>Session summary</b>

                  <p>{summary.summary}</p>

                  <small>
                    {summary.frames} indexed ·{" "}
                    {summary.alerts} alert flags
                  </small>

                </div>

              )}

            </article>

            {/* ASK ABOUT HISTORY */}

            <article className="panel ask-panel">

              <div className="panel-heading">

                <div>
                  <span className="section-kicker">
                    03 / CONTEXT
                  </span>

                  <h2>Ask about history</h2>
                </div>

              </div>

              <form
                className="search-form"
                onSubmit={askAgent}
              >

                <Sparkles size={17} />

                <input
                  value={question}
                  onChange={(e) =>
                    setQuestion(e.target.value)
                  }
                  placeholder="Which vehicles appeared today?"
                  aria-label="Ask about event history"
                />

                <button type="submit">
                  Ask
                </button>

              </form>

              {answer && (

                <div className="answer">

                  <label>
                    RETRIEVED EVIDENCE ·{" "}
                    {answer.evidence_count ?? "—"} MATCHES
                  </label>

                  <p>{answer.answer}</p>

                </div>

              )}

            </article>

          </div>

          {/* EVENT LOG */}

          <aside className="panel event-panel">

            <div className="panel-heading">

              <div>
                <span className="section-kicker">
                  04 / REVIEW
                </span>

                <h2>Event log</h2>
              </div>

              <span className="count-pill">
                {alertCount}
              </span>

            </div>

            <div className="event-list">

              {alerts.length ? (

                alerts.map((item) => (

                  <div
                    className="event"
                    key={item.id}
                  >

                    <span
                      className={`event-symbol ${
                        String(
                          item.severity
                        ).toLowerCase()
                      }`}
                    >
                      <AlertTriangle size={15} />
                    </span>

                    <div className="event-content">

                      <div className="event-top">

                        <b>
                          {(
                            item.category ||
                            "Security event"
                          ).replaceAll("_", " ")}
                        </b>

                        <time>
                          {fmtTime(item.time)}
                        </time>

                      </div>

                      <p>
                        {item.reason ||
                          item.message ||
                          "Potential event detected."}
                      </p>

                      <small>
                        {item.frame ||
                          "FRAME REFERENCE"}
                      </small>

                    </div>

                  </div>

                ))

              ) : (

                <div className="clear-state">

                  <span className="clear-icon">
                    <ShieldCheck size={24} />
                  </span>

                  <b>No flagged events</b>

                  <p>
                    New security observations will
                    appear here when the scan detects
                    a rule match.
                  </p>

                </div>

              )}

            </div>

            <div className="event-footer">

              <span className="live-dot" />

              {running
                ? "Monitoring every 15 seconds"
                : "Monitoring paused"}

              <button
                onClick={() =>
                  setRunning((v) => !v)
                }
              >
                {running
                  ? "Pause"
                  : "Resume"}
              </button>

            </div>

          </aside>

        </section>

        {/* FOOTER */}

        <footer className="footer">

          <span>
            AERIAL WATCH <i>·</i> PROTOTYPE
          </span>

          <span>
            Telemetry and frame content are
            simulated for demonstration.
          </span>

          <a
            href={`${API}/docs`}
            target="_blank"
            rel="noreferrer"
          >
            API documentation
            <ArrowUpRight size={13} />
          </a>

        </footer>

      </main>

    </div>
  );
}

// --------------------------------------------------
// TELEMETRY METRIC COMPONENT
// --------------------------------------------------

function Metric({
  icon,
  label,
  value,
  sub,
  tone = ""
}) {
  return (
    <article className={`metric ${tone}`}>

      <div className="metric-top">

        <span className="metric-icon">
          {icon}
        </span>

        <span>{label}</span>

      </div>

      <strong>{value}</strong>

      <small>{sub}</small>

    </article>
  );
}

export default App;
