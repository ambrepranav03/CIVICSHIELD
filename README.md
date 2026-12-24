# CivicShield 2.0 — Open-Source Intelligence Platform

A local-first public-interest research tool. It searches selected public sources, records evidence links, coordinates nine specialist analysis workspaces, and generates a consolidated HTML/PDF report.

## Windows quick start
1. Extract the ZIP.
2. Open the extracted `CIVICSHIELD_2.0` folder.
3. Double-click `run_windows.bat`.
4. Wait for dependencies to install, then use http://127.0.0.1:8000.

Python 3.10+ and internet access are required for first-time dependency installation and online collection. The app runs locally on your machine.

## Sources
- GDELT DOC API: public news article discovery.
- Google News RSS: public news search results.
- Wikimedia Commons API: openly indexed media records and thumbnails.

Sources may be unavailable, rate-limited, incomplete, or change their response formats. Failures are shown in the report. The app does not crawl arbitrary websites or bypass access controls. YouTube/video metadata integration is not enabled in this release; it does not claim to analyse online videos.

## Local AI
Ollama is optional. If it is running at `http://127.0.0.1:11434` with a model installed, CivicShield uses the first installed model for a cautious summary. Without Ollama, the report still completes with a transparent notice. Install Ollama separately and choose a model that fits your computer's RAM; no paid key is required.

## What the nine workspaces do
1. Open-Source Discovery — fetches news and public media metadata.
2. Source Verification — checks links and provider/source metadata; does not certify truth.
3. Visual Evidence Review — displays accessible Wikimedia media metadata and thumbnails.
4. Media Forensics — currently reports forensic capability limitations; it does not issue deepfake verdicts.
5. Event Correlation — identifies repeated terms as leads, not proof of a shared event.
6. Geospatial Context — records the supplied location context; does not geolocate people.
7. Context & Contradiction Review — flags duplicate titles and review cautions.
8. Historical Context — searches this installation's prior investigations.
9. Independent Evidence Auditor — audits evidence counts, URLs, collection errors and limitations.

The agent workspaces are separate, visible processing stages, not nine independent LLMs. Only the optional summary uses a local LLM in this release. This is deliberate and disclosed.

## PDF reports
After the investigation completes, choose **Export PDF Report**. PDF generation uses ReportLab.

## Tests
Run:
```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

## Safety and limitations
- Public information only; no account intrusion, paywall bypass, private-media access, individual tracking, profiling, or threat prediction.
- Media search is currently Wikimedia Commons only. A retrieved thumbnail is not a forensic authenticity assessment.
- No deepfake classifier or video-frame analysis is included in this release.
- A source link does not prove the linked claim. Human verification is essential.
- Keep the app bound to 127.0.0.1; do not expose it publicly without adding authentication and security controls.
