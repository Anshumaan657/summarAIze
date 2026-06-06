import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AlertCircle,
  Braces,
  ClipboardList,
  FileText,
  Loader2,
  Moon,
  Monitor,
  Network,
  Play,
  Sparkles,
  Sun,
} from "lucide-react";
import mermaid from "mermaid";
import "./styles.css";

const API_BASE_URL = "http://127.0.0.1:8000";

const THEME_OPTIONS = [
  { value: "system", label: "System", icon: <Monitor size={16} /> },
  { value: "light", label: "Light", icon: <Sun size={16} /> },
  { value: "dark", label: "Dark", icon: <Moon size={16} /> },
];

function configureMermaid(theme) {
  const isDark = theme === "dark";

  mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    theme: "base",
    themeVariables: {
      primaryColor: isDark ? "#20334d" : "#eaf2ff",
      primaryTextColor: isDark ? "#eff6ff" : "#152033",
      primaryBorderColor: isDark ? "#7aa2d6" : "#5474a8",
      lineColor: isDark ? "#96b8df" : "#46617e",
      secondaryColor: isDark ? "#253b30" : "#f2f7ea",
      tertiaryColor: isDark ? "#46371e" : "#fff6df",
      background: isDark ? "#111827" : "#ffffff",
      mainBkg: isDark ? "#20334d" : "#eaf2ff",
      fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif",
    },
  });
}

function App() {
  const [url, setUrl] = useState("");
  const [transcript, setTranscript] = useState("");
  const [extractiveSummary, setExtractiveSummary] = useState([]);
  const [abstractiveSummary, setAbstractiveSummary] = useState("");
  const [summarySource, setSummarySource] = useState("");
  const [flowchart, setFlowchart] = useState("");
  const [error, setError] = useState("");
  const [activeAction, setActiveAction] = useState("");
  const [flowchartSvg, setFlowchartSvg] = useState("");
  const [themePreference, setThemePreference] = useState(() => {
    return localStorage.getItem("summaraize-theme") || "system";
  });
  const [systemTheme, setSystemTheme] = useState(() => {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  const flowchartId = useMemo(() => `flowchart-${Date.now()}`, []);
  const renderCount = useRef(0);

  const isLoading = Boolean(activeAction);
  const canSubmit = url.trim().length > 0 && !isLoading;
  const resolvedTheme = themePreference === "system" ? systemTheme : themePreference;

  useEffect(() => {
    const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");

    function handleThemeChange(event) {
      setSystemTheme(event.matches ? "dark" : "light");
    }

    mediaQuery.addEventListener("change", handleThemeChange);
    return () => mediaQuery.removeEventListener("change", handleThemeChange);
  }, []);

  useEffect(() => {
    localStorage.setItem("summaraize-theme", themePreference);
    document.documentElement.dataset.theme = resolvedTheme;
    configureMermaid(resolvedTheme);
  }, [themePreference, resolvedTheme]);

  useEffect(() => {
    async function renderFlowchart() {
      if (!flowchart) {
        setFlowchartSvg("");
        return;
      }

      try {
        const renderId = `${flowchartId}-${renderCount.current}`;
        renderCount.current += 1;
        const { svg } = await mermaid.render(renderId, flowchart);
        setFlowchartSvg(svg);
      } catch {
        setFlowchartSvg("");
      }
    }

    renderFlowchart();
  }, [flowchart, flowchartId, resolvedTheme]);

  async function callApi(endpoint, actionName) {
    setError("");
    setActiveAction(actionName);

    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ url: url.trim() }),
      });

      const data = await response.json();

      if (data.error) {
        setError(data.error);
        return null;
      }

      return data;
    } catch {
      setError("Could not reach the SummarAIze backend.");
      return null;
    } finally {
      setActiveAction("");
    }
  }

  async function fetchTranscript() {
    const data = await callApi("/fetch_transcript", "transcript");
    if (data?.transcript) {
      setTranscript(data.transcript);
    }
  }

  async function summarizeVideo() {
    const data = await callApi("/summarize", "summary");
    if (data?.extractive_summary || data?.summary) {
      setExtractiveSummary(data.extractive_summary || data.summary || []);
      setAbstractiveSummary(data.abstractive_summary || "");
      setSummarySource(data.summary_source || "tfidf");
    }
  }

  async function generateFlowchart() {
    const data = await callApi("/generate_flowchart", "flowchart");
    if (data?.flowchart) {
      setFlowchart(data.flowchart);
    }
  }

  return (
    <main className="app-shell">
      <section className="topbar" aria-labelledby="app-title">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">
            <Sparkles size={32} />
          </div>
          <div>
            <h1 id="app-title">SummarAIze</h1>
            <p>Turn YouTube videos into transcripts, summaries, and flowcharts.</p>
          </div>
        </div>

        <div className="theme-control" aria-label="Theme">
          {THEME_OPTIONS.map((option) => (
            <button
              key={option.value}
              className={themePreference === option.value ? "selected" : ""}
              type="button"
              onClick={() => setThemePreference(option.value)}
              title={`${option.label} theme`}
            >
              {option.icon}
              <span>{option.label}</span>
            </button>
          ))}
        </div>
      </section>

      <section className="control-panel">
        <label className="url-field" htmlFor="youtube-url">
          <span>YouTube URL</span>
          <input
            id="youtube-url"
            type="url"
            value={url}
            placeholder="https://www.youtube.com/watch?v=..."
            onChange={(event) => setUrl(event.target.value)}
          />
        </label>

        <div className="action-grid">
          <ActionButton
            icon={<FileText size={20} />}
            label="Transcript"
            loading={activeAction === "transcript"}
            disabled={!canSubmit}
            onClick={fetchTranscript}
          />
          <ActionButton
            icon={<ClipboardList size={20} />}
            label="Summarize"
            loading={activeAction === "summary"}
            disabled={!canSubmit}
            onClick={summarizeVideo}
          />
          <ActionButton
            icon={<Network size={20} />}
            label="Flowchart"
            loading={activeAction === "flowchart"}
            disabled={!canSubmit}
            onClick={generateFlowchart}
          />
        </div>

        {error ? (
          <div className="error-banner" role="alert">
            <AlertCircle size={18} />
            <span>{error}</span>
          </div>
        ) : null}

        <div className="status-strip">
          <span className={transcript ? "ready" : ""}>Transcript</span>
          <span className={extractiveSummary.length || abstractiveSummary ? "ready" : ""}>Summary</span>
          <span className={flowchart ? "ready" : ""}>Flowchart</span>
        </div>
      </section>

      <section className="results-layout" aria-label="Results">
        <ResultPanel
          icon={<FileText size={18} />}
          title="Transcript"
          meta={transcript ? `${transcript.split(/\s+/).filter(Boolean).length} words` : "Waiting"}
          empty="No transcript yet."
        >
          {transcript ? <p className="transcript-text">{transcript}</p> : null}
        </ResultPanel>

        <ResultPanel
          icon={<ClipboardList size={18} />}
          title="Extractive Summary"
          meta={extractiveSummary.length ? `${extractiveSummary.length} points` : "Waiting"}
          empty="No extractive summary yet."
        >
          {extractiveSummary.length ? (
            <ul className="summary-list">
              {extractiveSummary.map((point, index) => (
                <li key={`${point}-${index}`}>{point.replace(/^\*\s*/, "")}</li>
              ))}
            </ul>
          ) : null}
        </ResultPanel>

        <ResultPanel
          icon={<Sparkles size={18} />}
          title="Abstractive Summary"
          meta={summarySource === "gemini" ? "Gemini" : summarySource ? "Fallback" : "Waiting"}
          empty="No abstractive summary yet."
          wide
        >
          {abstractiveSummary ? (
            <p className="abstractive-text">{abstractiveSummary}</p>
          ) : null}
        </ResultPanel>

        <ResultPanel
          icon={<Network size={18} />}
          title="Flowchart"
          meta={flowchart ? "Rendered" : "Waiting"}
          empty="No flowchart yet."
          wide
        >
          {flowchart ? (
            <div className="flowchart-stack">
              {flowchartSvg ? (
                <div
                  className="flowchart-preview"
                  dangerouslySetInnerHTML={{ __html: flowchartSvg }}
                />
              ) : (
                <pre className="code-output">{flowchart}</pre>
              )}
              <details className="code-details">
                <summary>
                  <Braces size={16} />
                  Mermaid code
                </summary>
                <pre className="code-output">{flowchart}</pre>
              </details>
            </div>
          ) : null}
        </ResultPanel>
      </section>
    </main>
  );
}

function ActionButton({ icon, label, loading, disabled, onClick }) {
  return (
    <button className="action-button" type="button" disabled={disabled} onClick={onClick}>
      {loading ? <Loader2 className="spin" size={18} /> : icon}
      <span>{label}</span>
    </button>
  );
}

function ResultPanel({ icon, title, meta, empty, children, wide = false }) {
  const hasContent = React.Children.count(children) > 0;

  return (
    <article className={`result-panel ${wide ? "wide" : ""}`}>
      <header>
        <div>
          {icon}
          <h2>{title}</h2>
        </div>
        <span className="panel-meta">
          <Play size={14} aria-hidden="true" />
          {meta}
        </span>
      </header>
      <div className="panel-body">
        {hasContent ? children : <p className="empty-state">{empty}</p>}
      </div>
    </article>
  );
}

createRoot(document.getElementById("root")).render(<App />);
