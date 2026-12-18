# LogPilot AI

A Streamlit prototype for system-log analysis and troubleshooting.

## Features
- Upload `.log`, `.txt`, or `.csv` text files
- Paste logs or load fictional demo logs
- Keyword-based severity classification and event filtering
- Local summary and severity chart
- Optional Groq AI analysis with cautious troubleshooting suggestions
- Export parsed events to CSV

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud
1. Upload `app.py`, `requirements.txt`, and this README to a GitHub repository.
2. In Streamlit Community Cloud, choose **Create app** and select the repository, branch, and `app.py`.
3. Deploy the app.
4. Open the deployed app's **Settings → Secrets** and add:
```toml
GROQ_API_KEY = "paste-your-own-key-here"
```
5. Save and reboot the app. Keep your real API key private; never commit it to GitHub.

## Limitations and privacy
- This prototype analyzes only logs uploaded, pasted, or supplied as demo data. It does not automatically collect live logs from the visitor's computer.
- Remove passwords, access tokens, personal information, and company-confidential data before sending logs to any AI service.
- AI explanations are hypotheses, not guaranteed root causes. Review recommendations before applying them.
- This is not an endpoint security product and does not automatically execute repair commands.
