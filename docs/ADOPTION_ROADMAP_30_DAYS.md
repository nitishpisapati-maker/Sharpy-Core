# A realistic 30-day adoption plan

This plan grows a small developer community through useful feedback. It does
not assume a public release is approved. Finish the publication checklist and
get the necessary ownership/license review before any public launch.

## Days 1–7: make the project reviewable

- Confirm ownership and an approved license with the copyright holder and a parent/guardian.
- Complete the dependency-license and privacy review.
- Ask two or three trusted developers to review the API and setup instructions privately.
- Capture reproducible install, indexing, search, failure, and cleanup notes on a clean test folder.
- Fix only issues supported by a reproduction; keep a short changelog.

## Days 8–14: invite a small pilot (only after publication approval)

- Publish the reviewed source and a pre-release with the support matrix and clear limitations.
- Invite a small group of Python developers who build local search or RAG tools.
- Ask testers to use synthetic or non-sensitive files and report OS/Python versions plus reproduction steps.
- Triage issues weekly; label bugs, documentation problems, and feature proposals separately.

## Days 15–21: improve onboarding and reliability

- Prioritize first-run setup, format support clarity, error messages, and index reset behavior.
- Add regression tests for confirmed issues and run the cross-platform CI matrix.
- Publish updated benchmarks only when the corpus, hardware, command, and environment are recorded.
- Review external contributions and dependency updates before merging.

## Days 22–30: decide what to sustain

- Summarize verified installs, issue reports, merged external contributions, and active downstream use.
- Ask pilot users what they actually integrated and where Sharpy Core saved work.
- Publish a small release only if CI is green and a second reviewer approves it.
- Choose the next month based on real feedback; avoid adding features solely to inflate download or contributor metrics.

## What to measure

Track repository visits, package installs, unique users where the registry
actually provides them, downstream dependencies, issue response time, verified
bug reproductions, and external contributions. State the source and date for
each metric. Downloads alone do not prove active users or product value.
