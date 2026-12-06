# VisitRelay

Source-linked appointment preparation: real Vosk transcription → reviewed excerpts → patient confirmation → receiving-staff questions → patient replies → staff readiness → immutable patient-prepared handoff.

Live: https://123.207.221.202/visitrelay/

Demo video (2:14, edited capture of the actual deployed application): https://youtu.be/PPWvoWCh0M8

This is a fictional workflow demonstration. It is not diagnosis, triage, a prescribing tool, or a verified medical record. No real clinic is contacted.

## Run

Python 3.9+ (server) and Vosk's Python package (speech worker):

```sh
python3 -m venv .venv
.venv/bin/pip install vosk
# Download/extract the official Apache-2.0 small English model:
# https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
export VOSK_PYTHON="$PWD/.venv/bin/python"
export VOSK_MODEL="$PWD/models/vosk-model-small-en-us-0.15"
python3 server.py
# http://127.0.0.1:8777/
python3 -m unittest discover -s tests -v
python3 evaluate.py
```

Optional `VISIT_DB` (default data/visitrelay.db), `VISIT_PORT` (8777), `VISIT_PREFIX` (empty). A `/visitrelay/` reverse proxy should set VISIT_PREFIX=/visitrelay and forward Host and X-Forwarded-Proto. Server binds loopback. On Windows set the environment variables to absolute Windows paths and run the virtual environment Python for model inference. No frontend packages/CDN/paid API.

## End-to-end demo

1. Start an isolated workspace with eight clearly marked fictional sample records, or prepare a fresh appointment in the patient perspective. Existing workspaces can use **Add sample appointments**; it is repeatable and preserves existing records, up to the 12-record workspace limit.
2. Select a bundled fictional voice note and run recognition. The result is produced by a real Vosk subprocess, not read from the reference script. Five synthetic WAVs are included; the public demo accepts no patient recordings.
3. Play each timed excerpt, compare to the recording/reference, correct text, choose a section and mark checked. Save each excerpt. Original ASR text and timestamps are retained.
4. Confirm the note. Switch to receiving-staff perspective; ask a written question. Switch to patient perspective and answer it. Return to staff and mark the note checked. Patient can reopen before the final release, requiring the cycle to be confirmed again.
5. In patient perspective, lock the handoff. Download JSON/readable brief. The snapshot includes reviewed text, original ASR, time ranges, correction notes, Q&A and recording fingerprint. Locked cases cannot be rewritten through the API. Create a separate appointment to continue.

The role switch mints one-use links inside a self-owned synthetic demo workspace. It models workflow permissions, NOT proof of patient or clinical identity. Both trusted demo roles can invite the paired role. Separate sessions enforce role action permissions and tenant boundaries; a real deployment needs verified identities, institutional access policy, consent, encrypted backups and a clinical governance review. No such deployment is claimed.

## Sample-record gallery

Eight illustrative records cover two drafts, two patient-confirmed notes, two clarification threads, one ready note and one locked handoff. Search by title/situation and filter by all five statuses; counts come from records in the current workspace, including any records you create yourself. Sample conversations, checked states and the initial locked handoff are staged examples, not evidence of real patient reviews, staff work, appointments or adoption. The record header and exported JSON retain that provenance. The audit trail logs a single `demo.loaded` event for each imported starting state rather than inventing patient/staff actions. Subsequent interactions are actual API operations.

Four underlying synthetic WAVs were genuinely recognized once with the existing Vosk runtime; word results, source times, model and generation time are frozen in `web/samples/recognized.json`. `artifacts/build-demo-corpus.py` reproduces this corpus. Sample records label their transcripts **PRELOADED VOSK RESULT**, while new recognition remains a live model subprocess. Sample audio is referenced from shared assets rather than copied per record. Samples do not expand the frozen evaluation set, patient count, or accuracy claims. Each visitor receives isolated editable copies; the backend's quota and role/version gates still apply.

## AI method

Vosk API and vosk-model-small-en-us-0.15 (Apache-2.0) provide Kaldi-based acoustic recognition and word timestamps. Deterministic code groups words on >0.65-second gaps or 12 words. There is no generative medical summary or automatic symptom/medication extraction. The person reviewing chooses the section; the model cannot prescribe, prioritize patients, or decide what is medically true. Confidence is displayed but every excerpt requires review, even when confidence is high.

Inference is serialized, times out after 55 seconds, and runs in a child process released after use. Public app limits samples to bundled mono, 16-bit, 16 kHz PCM WAVs under 45 seconds. Original fictional audio is retained with the case; intermediate recognition files are temporary. Workspace sessions expire in seven days, but that is not a guaranteed data-deletion schedule. Do not enter real private health information. No analytics, request-body logging, third-party speech upload, real appointment scheduling or automatic communications.

## Evaluation

`evaluate.py` computes lowercase-alphanumeric word Levenshtein error rate. The UI development clip `visit` is excluded. Four scripts/recordings (timing, access, medicine, hearing) were frozen before model evaluation, without model tuning. Each is Microsoft Zira Desktop synthetic English speech, generated locally using Windows System.Speech; no patient voice. Micro WER is 2 errors / 94 reference words = 2.13%. All outputs and elapsed times are in web/evaluation.json. In the hearing clip Vosk omits "a" and changes "appointment" to "appointments", despite mean confidence 0.989. This demonstrates that high confidence can still contain mistakes.

Measured recognition time was 2.298–2.785 seconds per synthetic note (mean 2.459 seconds, calculated from the four recorded elapsed times). Inference runs in a local Vosk process with zero billed external speech-API requests, so external inference API cost is US$0 per note. This excludes hosting, electricity, development and human review; it is not total care cost or evidence of clinical time savings.

This tiny, single-TTS-voice set does not establish clinical accuracy, generalization to real accents/noise, or patient benefit. No real patients or clinicians were tested. A typed reference is an oracle comparison, not a practical alternative recognizer. An additional month would recruit consenting users with diverse speech, establish clinically material-error annotations, test noisy/accented speech and improve accessibility under professional supervision.

## Who benefits, and who could be harmed

Potential users include people who forget appointment questions, find typing difficult, or need a written account to share with a receiving team. Benefits are a proposed workflow hypothesis, not a measured clinical outcome. Misheard negation, duration, dose or medicine names can harm someone if the brief is treated as authoritative. Shared session links or an unprotected real deployment could expose private health data. Mandatory source review, explicit uncertainty, retained original audio and final patient confirmation reduce some failure paths but do not prove safety. The demo is for routine preparation; it must not be used to decide whether urgent care is needed.

## Technical rigor

SQLite WAL persists workspaces, hashed sessions/invitations, audio, raw word results, edited excerpts, questions, state and audit trail. Versioned write transactions reject stale edits. Model results compare the version again after inference so a slow recognition job cannot overwrite another editor's changes. Publication freezes a packet and hashes its content. Limits cap storage, cases, writes and recognition concurrency. Eight unit/integration cases cover the full patient/staff cycle, blocking requirements, locked release, role/tenant separation, stale writes, one-use links, grouping, metric validation, sample import idempotency, source matching, gallery continuation, provenance and quota. This is not a security or clinical certification.

## Attribution and work dates

Built December 5, 2026 Beijing time with Codex assistance for design, implementation, tests, evaluation and documentation. No claim that work was unaided. Base CSS and session/transaction patterns are adapted from the same day's Handoff project; the short ASR worker is reused from our December 4 Fieldworks/QuietCaption prototype. New work: appointment case model, source-linked excerpt review, patient/staff state machine, clarification loop, frozen handoff, healthcare-specific test fixtures and actual ASR evaluation. AI for Medicine explicitly allows new and previously published projects. This project is not entered in another contest. Original application code MIT. Vosk/model Apache-2.0; Python and SQLite standard runtime. No external patient dataset, copied patient record or competitor asset.
