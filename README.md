# AI Video Factory

A Python-based foundation for a zero-budget automated video production system.

## Project goals

- Research fresh topics each day.
- Produce a target of three original videos per day, subject to free compute and service quotas.
- Draft and fact-check scripts with traceable sources.
- Generate narration with Piper, visuals/animations with Blender and Python, and final renders with FFmpeg.
- Store finished MP4s and project metadata in Google Drive.
- Publish through official platform APIs only after the required account permissions are approved.
- Provide reliable status reporting, retries, and quota-aware pauses.

## Non-negotiable operating rules

- No paid APIs, subscriptions, hosting, or trial-to-paid services.
- Never enter payment details or trigger a charge.
- If a free quota or platform limit is reached, pause the affected task and report it.
- Never claim a video was uploaded or published unless the platform confirms it.
- Keep credentials in GitHub Actions Secrets or a private local `.env` file. Never commit secrets.
- Platform publishing depends on each platform's current API access, review, and account eligibility.

## Current implementation status

**Full daily video production is not active yet.** The English Piper voice has successfully generated and validated a real WAV sample in GitHub Actions. The first end-to-end vertical MP4 smoke test has passed: Piper generated narration, Python created original artwork, subtitles were added, FFmpeg rendered the MP4, and ffprobe validated the file. A separate free GitHub Actions workflow now runs RSS topic research daily at 02:00 Pakistan time (UTC+5), deduplicates candidates in SQLite, and saves a Markdown report plus database as a seven-day artifact. This research workflow has passed its first live run. It only collects candidate topics; it does not fact-check or approve scripts. A read-only HTML script review dashboard and a manual GitHub Actions review workflow are implemented. The review workflow records an approval or rejection in the persistent ledger; approval requires final reviewed narration, and previously reviewed decisions cannot be changed. An approval-gated production command now combines Piper narration, original Pillow-generated vertical artwork, SRT captions, and FFmpeg MP4 rendering. A manual GitHub Actions workflow can run this production pipeline and preserve the MP4 and project files as a seven-day artifact. This production workflow is not yet validated end-to-end on a real approved script. Three-video daily production, Google Drive upload, public publishing, and a live hosted dashboard are not active yet.

## Technology choices

- Python 3.11+
- Piper TTS
- FFmpeg / ffprobe
- Blender and Python-generated graphics
- GitHub Actions for free scheduled orchestration, subject to GitHub's usage limits
- Google Drive free storage, subject to its storage quota
- Official YouTube, Instagram, and TikTok APIs where access is granted

## Quick start (local diagnostics)

1. Install Python 3.11 or newer.
2. Copy `config/settings.example.toml` to `config/settings.toml`.
3. Install the project:

   ```bash
   python -m pip install -e .
   ```

4. Run diagnostics:

   ```bash
   video-factory doctor
   video-factory plan
   ```

For development tests:

```bash
python -m pip install -e ".[test]"
pytest
```

The example config deliberately leaves all external integrations disabled. Do not add credentials to the TOML file or commit your private `settings.toml`.


## English narration setup (Piper)

The default voice is `en_US-joe-medium` (US English). Piper's current commercial-use reference lists this voice as CC0, and the current upstream model card identifies its training base as rdh (CC0). The production workflow now fetches and retains the model card, and stops unless that downloaded card says the dataset is CC0 and the model was fine-tuned from the rdh base. Do not use `en_US-lessac-medium` for monetized content; Piper documents its Lessac dataset as research-only. See the [voice commercial-use list](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) and [voice licensing notes](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md).

Install Piper locally (free, no subscription):

```bash
python -m pip install -e ".[narration]"
python -m piper_tts.download_voices en_US-joe-medium --data-dir models/piper
```

Keep the downloaded `MODEL_CARD` beside the model and verify its `Training` section identifies the current CC0 `rdh` base before using it. The model weights are ignored by Git and should not be committed. The CLI uses `python -m piper_tts` with the model at `models/piper/en_US-joe-medium.onnx`.

## Planned implementation sequence

1. Production data model, run ledger, and safe configuration — implemented.
2. Fresh-topic RSS research, source capture, deduplication, and daily GitHub Actions schedule — implemented and first run passed.
3. Automatic source-led script preparation — implemented: up to five readable article candidates are converted into pending-review drafts; audio/video programme pages are skipped, and the queue scans further back to fill the requested count. Source deduplication and private-network URL protections are enabled. Drafts are not AI-generated or fact-checked and remain locked pending human approval.
4. Script review dashboard and manual approval workflow — implemented; approval requires final reviewed narration and decisions are immutable. Independent claim corroboration remains a human task.
5. Piper narration and deterministic visual generation — real voice and visual smoke tests passed.
6. Approval-gated production command: Piper narration, original Pillow artwork, SRT captions, FFmpeg MP4 — implemented; automated cloud run awaits an approved-script end-to-end test.
6. Google Drive uploader and optional workflow integration — implemented; one-time OAuth setup and live upload test remain.
7. Official platform publishing integrations and quota-aware retries.
8. Remote status dashboard and operational alerts.
9. GitHub Actions scheduling only after the complete pipeline passes end-to-end tests.

## License

No license has been selected yet. Until one is added, normal copyright restrictions apply.
