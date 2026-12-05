# Validation · December 5, 2026 Beijing time

Six workflow tests pass on Windows Python 3.9 and Ubuntu Python 3.12. JavaScript syntax checked with Node.

Sample gallery update: eight tests now pass on Windows Python 3.9, adding checks for all five sample states, repeated import, tenant isolation, matching audio fingerprints, sample snapshot hashes, continued clarification/release with retained provenance and the 12-record quota. Eight fictional sample records are explicitly labelled; their initial reviews and messages are illustrative. No new clinical or user-adoption claim. Shared sample audio avoids per-record WAV copies.

The same eight tests pass on deployed Ubuntu Python 3.12. Public browser verification imported eight examples while preserving the previous locked record (nine total); stage counts were 2 drafts, 2 staff-review, 2 clarification, 1 ready and 2 locked. Searching `interpreter` returned two matches; the clarification filter returned two. The interpreter example accepted a fictional language-preference reply, advanced to version 2, and retained that reply after a reload. The read-only initial snapshot is retained with its source provenance. Screenshot inspection at the current 919px panel width showed the populated cards, search and status controls without horizontal overflow.

Public HTTPS browser run: isolated workspace → prepare appointment → select hearing sample → real Vosk inference (21 words, 2.477 seconds) → play all three source excerpts → restore "a" and singular "appointment" in the second excerpt → classify and save each excerpt → patient confirmation → staff asks printed-summary question → patient answers → staff checks → patient locks → actual JSON download. Export retained source ASR, review notes, audio time ranges and both clarification messages. Record version 10 is read only. Screenshots in artifacts are actual deployed pages, not mockups.

Evaluation: see web/evaluation.json and README for actual 2/94 word edits, reference scripts, outputs and limitations. No clinical testing.

Deployment: loopback HTTP behind existing HTTPS nginx. Service MemoryMax448M and serialized model subprocess; this is a resource cap, not an asserted measured peak. Existing OpenClaw/wxbot/wxbot-monitor active following deployment. Public demo uses bundled synthetic recordings only.
