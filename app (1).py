import os
import re
import json
from datetime import datetime
from collections import Counter

import pandas as pd
import streamlit as st

try:
    from groq import Groq
except ImportError:
    Groq = None

st.set_page_config(
    page_title="LogPilot AI",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
    .stApp { background: #0b1220; color: #e8eef9; }
    [data-testid="stSidebar"] { background: #111b2d; }
    .hero {
        padding: 1.4rem 1.6rem; border-radius: 18px;
        background: linear-gradient(120deg, #14233d, #192b45);
        border: 1px solid #2a3b55; margin-bottom: 1rem;
    }
    .hero h1 { margin: 0; color: #f4f7ff; }
    .hero p { color: #b9c7dc; margin-bottom: 0; }
    .small-note { color: #aab8cd; font-size: 0.88rem; }
    .severity-critical { color: #ff7b86; font-weight: 700; }
    .severity-warning { color: #ffc66d; font-weight: 700; }
    .severity-info { color: #8bc5ff; font-weight: 700; }
    div[data-testid="stMetric"] {
        background: #121e31; border: 1px solid #293951;
        padding: 14px; border-radius: 14px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🛠️ LogPilot AI</h1>
  <p>Your Personal AI System Monitoring & Troubleshooting Agent</p>
  <p class="small-note">Upload logs • Identify patterns • Understand errors • Get safer troubleshooting steps</p>
</div>
""", unsafe_allow_html=True)

# ---------- Demo data / parsing ----------
SAMPLE_LOGS = """2026-12-18 09:15:01 ERROR [Application] Application Error Event ID 1000: ExampleApp.exe crashed. Faulting module: example.dll
2026-12-18 09:15:04 WARNING [Network] DNS lookup timeout while connecting to api.example.test
2026-12-18 09:15:08 ERROR [Service] ExampleUpdater service failed to start. Error code 1053
2026-12-18 09:16:10 INFO [System] User session started successfully
2026-12-18 09:17:22 ERROR [Application] ExampleApp.exe crashed again. Event ID 1000
2026-12-18 09:18:05 WARNING [Disk] Low disk space warning: less than 10% free
2026-12-18 09:20:44 CRITICAL [System] Demo critical event: repeated service failure detected
"""

def classify_line(line: str) -> str:
    text = line.lower()
    if any(x in text for x in ["critical", "fatal", "panic", "kernel-power", "blue screen", "bsod"]):
        return "Critical"
    if any(x in text for x in ["error", "failed", "failure", "exception", "crash", "timeout", "denied"]):
        return "Error"
    if any(x in text for x in ["warning", "low disk", "retry", "slow"]):
        return "Warning"
    return "Info"

def extract_source(line: str) -> str:
    match = re.search(r"\[([^\]]+)\]", line)
    if match:
        return match.group(1)[:80]
    return "Unknown"

def parse_logs(raw_text: str) -> pd.DataFrame:
    rows = []
    for i, line in enumerate(raw_text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        severity = classify_line(line)
        rows.append({
            "Line": i,
            "Severity": severity,
            "Source": extract_source(line),
            "Event": line[:500],
        })
    return pd.DataFrame(rows, columns=["Line", "Severity", "Source", "Event"])

def local_summary(df: pd.DataFrame) -> str:
    if df.empty:
        return "No log lines were found. Upload a text log or paste sample log lines."
    counts = df["Severity"].value_counts().to_dict()
    frequent_sources = df["Source"].value_counts().head(3).to_dict()
    repeated = df[df["Severity"].isin(["Critical", "Error", "Warning"])]["Event"].value_counts().head(5)
    lines = [
        f"Reviewed {len(df)} non-empty log lines.",
        "Severity counts: " + ", ".join(f"{k}: {v}" for k, v in counts.items()) + ".",
        "Most common sources: " + (", ".join(f"{k} ({v})" for k, v in frequent_sources.items()) or "unknown") + ".",
    ]
    if not repeated.empty:
        lines.append("Repeated/high-attention entries:")
        lines.extend([f"- {event} (appeared {count} time(s))" for event, count in repeated.items()])
    lines.append("This is a basic keyword-based review, not a definitive diagnosis.")
    return "\n".join(lines)

def groq_analysis(raw_text: str, api_key: str, model: str) -> str:
    if not api_key:
        raise ValueError("Add your Groq API key in Streamlit Secrets or the sidebar.")
    if Groq is None:
        raise RuntimeError("Groq package is missing. Add groq to requirements.txt and redeploy.")
    client = Groq(api_key=api_key)
    # Limit payload to keep analysis focused and avoid sending a huge log file.
    excerpt = raw_text[:18000]
    prompt = f"""
You are LogPilot AI, a careful system-log troubleshooting assistant.
Analyze only the log excerpt provided. Do not claim certainty when evidence is incomplete.
Do not suggest destructive commands or automatic repairs. Recommend read-only checks first.
Mention that log contents may contain sensitive information and avoid repeating secrets.
Return concise Markdown with these headings:
1. Summary
2. Highest-priority events
3. Possible causes (label as hypotheses)
4. Recommended safe checks (numbered)
5. What evidence is missing
6. Confidence (Low/Medium/High and why)
Do not invent event details or claim you accessed the user's computer.

LOG EXCERPT:
{excerpt}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Be accurate, cautious, and evidence-based."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=1200,
    )
    return response.choices[0].message.content or "The AI returned an empty response."

# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    st.caption("AI analysis is optional. The dashboard can still summarize logs without an API key.")
    api_key = st.text_input(
        "Groq API key",
        value="",
        type="password",
        help="Prefer adding GROQ_API_KEY in Streamlit Cloud → App settings → Secrets.",
    )
    model = st.selectbox(
        "Groq model",
        options=["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        index=0,
    )
    st.divider()
    st.markdown("**Privacy & safety**")
    st.caption("Only analyze logs you are allowed to access. Remove passwords, tokens, personal data, and company secrets before sending logs to an AI API.")
    st.caption("This app does not monitor your computer live. It analyzes uploaded or demo log text.")

# ---------- Input ----------
st.subheader("1. Add system logs")
tab_upload, tab_paste, tab_demo = st.tabs(["📁 Upload a log", "📝 Paste log text", "🧪 Try demo data"])

if "log_text" not in st.session_state:
    st.session_state.log_text = ""

with tab_upload:
    uploaded = st.file_uploader(
        "Upload .log, .txt, or .csv file",
        type=["log", "txt", "csv"],
        help="For this prototype, text-based log files are supported.",
    )
    if uploaded is not None:
        try:
            st.session_state.log_text = uploaded.getvalue().decode("utf-8", errors="replace")
            st.success(f"Loaded {uploaded.name}")
        except Exception as exc:
            st.error(f"Could not read this file: {exc}")

with tab_paste:
    pasted = st.text_area("Paste log lines here", height=180, placeholder="Paste relevant system or application log lines...")
    if st.button("Use pasted logs", key="use_paste"):
        st.session_state.log_text = pasted
        st.success("Pasted log text is ready for analysis.")

with tab_demo:
    st.info("Demo events are fictional examples. They are not readings from your computer.")
    if st.button("Load demo logs", type="primary"):
        st.session_state.log_text = SAMPLE_LOGS
        st.success("Demo logs loaded.")

raw_text = st.session_state.log_text

if raw_text.strip():
    df = parse_logs(raw_text)
    st.divider()
    st.subheader("2. Log overview")

    total = len(df)
    critical_count = int((df["Severity"] == "Critical").sum()) if total else 0
    error_count = int((df["Severity"] == "Error").sum()) if total else 0
    warning_count = int((df["Severity"] == "Warning").sum()) if total else 0
    info_count = int((df["Severity"] == "Info").sum()) if total else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total events", total)
    c2.metric("Critical", critical_count)
    c3.metric("Errors", error_count)
    c4.metric("Warnings", warning_count)
    c5.metric("Info", info_count)

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("#### Events")
        severity_filter = st.multiselect(
            "Filter by severity",
            ["Critical", "Error", "Warning", "Info"],
            default=["Critical", "Error", "Warning", "Info"],
        )
        filtered = df[df["Severity"].isin(severity_filter)]
        st.dataframe(filtered, use_container_width=True, hide_index=True)
    with right:
        st.markdown("#### Severity distribution")
        chart_data = df["Severity"].value_counts().reindex(
            ["Critical", "Error", "Warning", "Info"], fill_value=0
        )
        st.bar_chart(chart_data)
        st.markdown("#### Local summary")
        st.write(local_summary(df))

    st.divider()
    st.subheader("3. AI investigation")
    st.write("Ask the AI to explain the provided log excerpt and suggest cautious next checks.")
    if st.button("Analyze logs with Groq AI", type="primary"):
        with st.spinner("Analyzing the log excerpt..."):
            try:
                secret_key = ""
                try:
                    secret_key = st.secrets.get("GROQ_API_KEY", "")
                except Exception:
                    secret_key = ""
                result = groq_analysis(
                    raw_text,
                    api_key or secret_key or os.environ.get("GROQ_API_KEY", ""),
                    model,
                )
                st.session_state["last_ai_analysis"] = result
            except Exception as exc:
                st.error(f"AI analysis could not run: {exc}")
    if st.session_state.get("last_ai_analysis"):
        st.markdown(st.session_state["last_ai_analysis"])

    st.divider()
    st.subheader("4. Export")
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download parsed events as CSV",
        data=csv_bytes,
        file_name="logpilot_parsed_events.csv",
        mime="text/csv",
    )
else:
    st.info("Upload a log file, paste log text, or load the demo data to get started.")

st.divider()
st.markdown(
    '<p class="small-note">LogPilot AI prototype • Uploaded/demo log analysis only • '
    'Not a replacement for a qualified IT administrator or endpoint security tool.</p>',
    unsafe_allow_html=True,
)
