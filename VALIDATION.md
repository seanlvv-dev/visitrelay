# Validation · December 5, 2026 Beijing time

Six workflow tests pass on Windows Python 3.9 and Ubuntu Python 3.12. JavaScript syntax checked with Node.

Public HTTPS browser run: isolated workspace → prepare appointment → select hearing sample → real Vosk inference (21 words, 2.477 seconds) → play all three source excerpts → restore "a" and singular "appointment" in the second excerpt → classify and save each excerpt → patient confirmation → staff asks printed-summary question → patient answers → staff checks → patient locks → actual JSON download. Export retained source ASR, review notes, audio time ranges and both clarification messages. Record version 10 is read only. Screenshots in artifacts are actual deployed pages, not mockups.

Evaluation: see web/evaluation.json and README for actual 2/94 word edits, reference scripts, outputs and limitations. No clinical testing.

Deployment: loopback HTTP behind existing HTTPS nginx. Service MemoryMax448M and serialized model subprocess; this is a resource cap, not an asserted measured peak. Existing OpenClaw/wxbot/wxbot-monitor active following deployment. Public demo uses bundled synthetic recordings only.
