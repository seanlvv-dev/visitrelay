## Inspiration
Preparing for an appointment often leaves voice notes, corrected text and unanswered questions in separate places. The useful unit is a traceable handoff, rather than a confident AI paragraph. VisitRelay is a working workflow hypothesis for routine appointment preparation.

## What it does
An isolated workspace carries a fictional appointment through patient and receiving-staff perspectives: real Vosk recognition, timed excerpt listening, human correction and classification, patient confirmation, written clarification, patient reply, staff readiness and a locked downloadable handoff. Original ASR, corrected text, source times, review notes, Q&A and recording fingerprint remain together. Every excerpt must be checked; unanswered questions block readiness. No diagnosis, urgency ranking, prescribing, or contact with a real clinic.

## How we built it
Python standard-library HTTP backend, SQLite WAL, vanilla JavaScript frontend and a real local Vosk/Kaldi speech model. Deterministic grouping uses pauses greater than 0.65 seconds or 12 words. There is no generative medical summary or automatic medical extraction; the reviewer selects categories. Versioned transactions reject stale edits; the ASR result checks its starting version again after inference. Locked packets are immutable through the API. Workspaces, role actions, one-use links, audio and audit records persist in SQLite. Public inference is serialized and accepts only five bundled synthetic recordings.

## Evaluation and challenges
Four synthetic English clips were frozen before evaluation; the UI development clip was excluded and the model was not tuned. Actual output has 2 Levenshtein word errors across 94 reference words: 2.13% micro WER. One clip omits "a" and changes "appointment" to "appointments" despite 0.989 mean confidence. The UI therefore requires review at every confidence. Full references, hypotheses and runtimes are downloadable. Six tests cover the complete clarification cycle, gates, locks, tenant/role separation, stale edits, one-use links and metric/source validation. We also ran the complete deployed HTTPS workflow and downloaded the real final packet.

## Who benefits, who could be harmed
Potential users include people who forget appointment questions, find typing difficult or prefer a written brief. No benefit or clinical outcome has been measured. Misheard negation, timing or medication names could harm someone if the draft is trusted. The four clean clips from one TTS voice do not establish clinical accuracy or performance on accents/noise. No real patients or clinicians participated. Perspective switching demonstrates workflow roles, not clinical identity. The public prototype accepts no real patient recordings and must not be used for emergencies or decisions about access to care.

## Accomplishments and what we learned
We built a complete stateful patient-to-staff-to-patient workflow where a model's mistake stays inspectable. The original source survives correction and final publication. High recognition confidence does not establish correctness; workflow checks and model evaluation need separate evidence.

## What's next
In the next month: recruit consenting participants with diverse speech under professional oversight, annotate clinically material errors, test noise/accent/accessibility cases, and design verified identities, consent, institutional access policies and retention before considering any real deployment.

## Attribution and work dates
Built December 5, 2026 Beijing time with Codex assistance. New work: appointment case model, source-linked excerpt review, role state machine, clarification loop, frozen handoff and actual ASR evaluation. Base CSS and session/transaction patterns reuse our same-day Handoff work; the short ASR worker reuses our December 4 Fieldworks/QuietCaption prototype. This contest allows previously published work; this application is not entered in another contest. Original code MIT; Vosk and its small English model Apache-2.0. Voice fixtures use Microsoft Zira Desktop synthetic speech. No patient dataset or competitor assets. The demo video is explicitly an edited capture of the actual deployed application with synthetic narration.
