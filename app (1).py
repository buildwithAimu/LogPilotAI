
import os
import re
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

# ---------- Improved colors and styling ----------
st.markdown("""
<style>
    /* Main background and general text */
    .stApp,
    [data-testid="stAppViewContainer"] {
        background-color: #0b1220;
        color: #f1f5f9;
    }

    [data-testid="stHeader"] {
        background-color: #0b1220;
    }

    [data-testid="stSidebar"] {
        background-color: #111c30;
        border-right: 1px solid #334155;
    }

    /* Readable text */
    p, li, label,
    [data-testid="stMarkdownContainer"],
    [data-testid="stWidgetLabel"] {
        color: #e2e8f0;
    }

    h1, h2, h3, h4, h5, h6 {
        color: #f8fafc !important;
    }

    [data-testid="stCaptionContainer"] {
        color: #bdcbe0 !important;
    }

    /* Sidebar text */
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] small {
        color: #e2e8f0;
    }

    /* Tabs */
    button[data-baseweb="tab"] {
        color: #e2e8f0 !important;
        font-weight: 600 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: #fb7185 !important;
        border-bottom-color: #fb7185 !important;
    }

    /* Text inputs */
    input, textarea,
    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea {
        background-color: #f8fafc !important;
        color: #172033 !important;
        caret-color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
    }

    /* Dropdown */
    [data-baseweb="select"] > div {
        background-color: #f8fafc !important;
        border-color: #cbd5e1 !important;
    }

    [data-baseweb="select"] * {
        color: #172033 !important;
    }

    /* File uploader */
    [data-testid="stFileUploader"] section {
        background-color: #f8fafc !important;
        border: 1px solid #cbd5e1 !important;
    }

    [data-testid="stFileUploader"] section,
    [data-testid="stFileUploader"] section * {
        color: #243247 !important;
    }

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button {
        background-color: #2563eb !important;
        color: #ffffff !important;
        border: 1px solid #3b82f6 !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
    }

    .stButton > button p,
    .stDownloadButton > button p {
        color: #ffffff !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background-color: #1d4ed8 !important;
        border-color: #60a5fa !important;
    }

    /* Main title banner */
    .hero {
        padding: 26px;
        border-radius: 16px;
        background: linear-gradient(120deg, #172554, #312e81);
        border: 1px solid #4338ca;
        margin-bottom: 20px;
    }

    .hero h1 {
        margin: 0;
        color: #ffffff !important;
        font-size: 2.5rem;
    }

    .hero p {
        color: #e0e7ff !important;
        margin-bottom: 5px;
    }

    .small-note {
        color: #cbd5e1 !important;
        font-size: 0.9rem;
    }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background-color: #162238;
        border: 1px solid #334155;
        padding: 15px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        color: #cbd5e1 !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }

    /* Alerts */
    [data-testid="stAlert"] {
        border-radius: 10px;
    }

    /* Data table */
    [data-testid="stDataFrame"] {
        border: 1px solid #334155;
        border-radius: 10px;
    }

    /* Chart text */
    [data-testid="stVegaLiteChart"] {
        background-color: #111c30;
        border-radius: 12px;
        padding: 8px;
    }

    /* Links */
    a {
        color: #93c5fd !important;
    }

    hr {
        border-color: #334155;
    }
</style>
""", unsafe_allow_html=True)


# ---------- Header ----------
st.markdown("""
<div class="hero">
    <h1>🛠️ LogPilot AI</h1>
    <p>Your Personal AI System Monitoring & Troubleshooting Agent</p>
    <p class="small-note">
        Upload logs • Identify patterns • Understand errors • Get safer troubleshooting steps
    </p>
</div>
""", unsafe_allow_html=True)


# ---------- Demo logs ----------
SAMPLE_LOGS = """2026-12-18 09:15:01 ERROR [Application] Application Error Event ID 1000: ExampleApp.exe crashed. Faulting module: example.dll
2026-12-18 09:15:04 WARNING [Network] DNS lookup timeout while connecting to api.example.test
2026-12-18 09:15:08 ERROR [Service] ExampleUpdater service failed to start. Error code 1053
2026-12-18 09:16:10 INFO [System] User session started successfully
2026-12-18 09:17:22 ERROR [Application] ExampleApp.exe crashed again. Event ID 1000
2026-12-18 09:18:05 WARNING [Disk] Low disk space warning: less than 10% free
2026-12-18 09:20:44 CRITICAL [System] Demo critical event: repeated service failure detected
"""


# ---------- Log classification ----------
def classify_line(line):
    text = line.lower()

    if any(word in text for word in [
        "critical", "fatal", "panic", "kernel-power",
        "blue screen", "bsod"
    ]):
        return "Critical"

    if any(word in text for word in [
        "error", "failed", "failure", "exception",
        "crash", "timeout", "denied"
    ]):
        return "Error"

    if any(word in text for word in [
        "warning", "low disk", "retry", "slow"
    ]):
        return "Warning"

    return "Info"


def extract_source(line):
    match = re.search(r"\[([^\]]+)\]", line)

    if match:
        return match.group(1)[:80]

    return "Unknown"


def parse_logs(raw_text):
    rows = []

    for number, line in enumerate(raw_text.splitlines(), start=1):
        line = line.strip()

        if not line:
            continue

        rows.append({
            "Line": number,
            "Severity": classify_line(line),
            "Source": extract_source(line),
            "Event": line[:500],
        })

    return pd.DataFrame(
        rows,
        columns=["Line", "Severity", "Source", "Event"]
    )


# ---------- Local summary ----------
def local_summary(df):
    if df.empty:
        return "No log lines were found."

    counts = df["Severity"].value_counts().to_dict()
    sources = df["Source"].value_counts().head(3).to_dict()

    important = df[
        df["Severity"].isin(["Critical", "Error", "Warning"])
    ]["Event"].value_counts().head(5)

    lines = [
        f"Reviewed {len(df)} non-empty log lines.",
        "Severity counts: " + ", ".join(
            f"{key}: {value}" for key, value in counts.items()
        ) + ".",
        "Most common sources: " + (
            ", ".join(f"{key} ({value})" for key, value in sources.items())
            or "Unknown"
        ) + ".",
    ]

    if not important.empty:
        lines.append("Important or repeated entries:")

        for event, count in important.items():
            lines.append(
                f"- {event} (appeared {count} time(s))"
            )

    lines.append(
        "This is a keyword-based review, not a definitive diagnosis."
    )

    return "\n".join(lines)


# ---------- Groq AI analysis ----------
def groq_analysis(raw_text, api_key, model):
    if not api_key:
        raise ValueError(
            "Add GROQ_API_KEY in Streamlit Secrets or enter your key in Settings."
        )

    if Groq is None:
        raise RuntimeError(
            "Groq package is missing. Add groq to requirements.txt."
        )

    client = Groq(api_key=api_key)
    excerpt = raw_text[:18000]

    prompt = f"""
You are LogPilot AI, a careful system-log troubleshooting assistant.

Analyze only the log excerpt provided.
Do not claim certainty when evidence is incomplete.
Do not suggest destructive commands or automatic repairs.
Recommend read-only checks first.
Do not repeat passwords, tokens, or secrets.
Do not claim you accessed the user's computer.

Return concise Markdown with these headings:
1. Summary
2. Highest-priority events
3. Possible causes (hypotheses)
4. Recommended safe checks
5. Missing evidence
6. Confidence and reason

LOG EXCERPT:
{excerpt}
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Be accurate, cautious, and evidence-based. "
                    "Never invent events."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=1200,
    )

    return (
        response.choices[0].message.content
        or "The AI returned an empty response."
    )


# ---------- Sidebar settings ----------
with st.sidebar:
    st.header("⚙️ Settings")

    st.caption(
        "AI analysis is optional. The dashboard can summarize logs without an API key."
    )

    api_key = st.text_input(
        "Groq API key",
        value="",
        type="password",
        help="For better security, add GROQ_API_KEY in Streamlit Cloud Secrets.",
    )

    model = st.selectbox(
        "Groq model",
        options=[
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
        ],
        index=0,
    )

    st.divider()
    st.markdown("### 🔒 Privacy & safety")

    st.caption(
        "Only analyze logs you are allowed to access. "
        "Remove passwords, tokens, personal data, and company secrets "
        "before sending logs to an AI API."
    )

    st.caption(
        "This prototype analyzes uploaded, pasted, or demo logs. "
        "It does not monitor your computer live."
    )


# ---------- Input section ----------
st.subheader("1. Add system logs")

tab_upload, tab_paste, tab_demo = st.tabs([
    "📁 Upload a log",
    "📝 Paste log text",
    "🧪 Try demo data",
])

if "log_text" not in st.session_state:
    st.session_state.log_text = ""

if "last_ai_analysis" not in st.session_state:
    st.session_state.last_ai_analysis = ""


with tab_upload:
    uploaded = st.file_uploader(
        "Upload .log, .txt, or .csv file",
        type=["log", "txt", "csv"],
        help="This prototype supports text-based log files.",
    )

    if uploaded is not None:
        try:
            st.session_state.log_text = uploaded.getvalue().decode(
                "utf-8", errors="replace"
            )
            st.success(f"Loaded {uploaded.name}")
        except Exception as exc:
            st.error(f"Could not read this file: {exc}")


with tab_paste:
    pasted = st.text_area(
        "Paste log lines here",
        height=180,
        placeholder="Paste relevant system or application log lines...",
    )

    if st.button("Use pasted logs", key="use_paste"):
        st.session_state.log_text = pasted
        st.session_state.last_ai_analysis = ""
        st.success("Pasted log text is ready for analysis.")


with tab_demo:
    st.info(
        "Demo events are fictional examples. "
        "They are not readings from your computer."
    )

    if st.button("Load demo logs", type="primary"):
        st.session_state.log_text = SAMPLE_LOGS
        st.session_state.last_ai_analysis = ""
        st.success("Demo logs loaded.")


# ---------- Analyze selected logs ----------
raw_text = st.session_state.log_text

if raw_text.strip():
    df = parse_logs(raw_text)

    st.divider()
    st.subheader("2. Log overview")

    total = len(df)
    critical_count = int((df["Severity"] == "Critical").sum())
    error_count = int((df["Severity"] == "Error").sum())
    warning_count = int((df["Severity"] == "Warning").sum())
    info_count = int((df["Severity"] == "Info").sum())

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total events", total)
    col2.metric("Critical", critical_count)
    col3.metric("Errors", error_count)
    col4.metric("Warnings", warning_count)
    col5.metric("Info", info_count)

    left, right = st.columns([1.35, 1])

    with left:
        st.markdown("#### 📋 Events")

        severity_filter = st.multiselect(
            "Filter by severity",
            ["Critical", "Error", "Warning", "Info"],
            default=["Critical", "Error", "Warning", "Info"],
        )

        filtered = df[df["Severity"].isin(severity_filter)]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True,
        )

    with right:
        st.markdown("#### 📊 Severity distribution")

        chart_data = df["Severity"].value_counts().reindex(
            ["Critical", "Error", "Warning", "Info"],
            fill_value=0,
        )

        st.bar_chart(chart_data)

        st.markdown("#### 📝 Local summary")
        st.write(local_summary(df))

    # ---------- AI investigation ----------
    st.divider()
    st.subheader("3. AI investigation")

    st.write(
        "Ask Groq AI to explain the provided logs and suggest safe next checks."
    )

    if st.button("Analyze logs with Groq AI", type="primary"):
        secret_key = ""

        try:
            secret_key = st.secrets.get("GROQ_API_KEY", "")
        except Exception:
            secret_key = ""

        final_key = (
            api_key
            or secret_key
            or os.environ.get("GROQ_API_KEY", "")
        )

        with st.spinner("Analyzing the log excerpt..."):
            try:
                result = groq_analysis(
                    raw_text,
                    final_key,
                    model,
                )

                st.session_state.last_ai_analysis = result

            except Exception as exc:
                st.error(f"AI analysis could not run: {exc}")

    if st.session_state.last_ai_analysis:
        st.markdown("### 🤖 AI analysis")
        st.markdown(st.session_state.last_ai_analysis)

    # ---------- CSV export ----------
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
    st.info(
        "Upload a log file, paste log text, or load the demo data to get started."
    )


# ---------- Footer ----------
st.divider()

st.markdown(
    '<p class="small-note">'
    'LogPilot AI prototype • Uploaded/demo log analysis only • '
    'Not a replacement for a qualified IT administrator or endpoint security tool.'
    '</p>',
    unsafe_allow_html=True,
)
