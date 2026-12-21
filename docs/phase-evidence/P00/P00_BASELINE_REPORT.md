# Project 26 — P00 Baseline adoption and characterization

Report status: **EVIDENCE SUBMITTED — ACCEPTANCE NOT CLAIMED.** P00 is **BLOCKED** for closure on owner decisions (revision/Phase 3 disposition, license/publication rights) and on supplying the approved instructions SHA, phase discussion link and decision IDs. All feasible characterization work from the ordered work items was executed and recorded. No original application source was changed. No next-phase work was started.

| Field | Value |
| --- | --- |
| Phase | P00 — Baseline adoption and characterization (P00-W01..W04, R00-01..R00-04, V00-01..V00-04) |
| Prepared | 2026-12-21 (UTC+5:30 local workstation) |
| Source repository | `https://github.com/abhay-coder-infocreon/AA008-CRM-Data-Migration-Mapping-Intelligence` |
| Starting / candidate SHA | `6a70681e9390c8b7a0c9784db7b9ed798716dcb5` |
| Tested source SHA | `6a70681e9390c8b7a0c9784db7b9ed798716dcb5` (clean `git archive`, `core.autocrlf=false`) |
| Local workspace HEAD before evidence | `cf78e1d14b0a68a57a32fe0d0de911b37e407d2d` (pre-existing local commits; source code byte-identical to candidate) |
| Phase 2.3 regression reference | `59efa996d47ada21d2348636c967cc1f780ae8ca` (executed: 33 passed; 9/9 decisions identical) |
| Adopted runtime code delta | NONE — only `docs/` evidence added in P00 |
| Repomix | `docs/phase-evidence/P00/repomix/repomix-output.xml`, SHA-256 `324916d0657f519343c91ca9314dfce1bea5e2caba5e36cd878598be04ae2b17`, 46 files / 47,672 tokens |
| Owner approval / Phase 3 disposition | PENDING (DEC-01 / IG-09) |
| License / publication rights | UNRESOLVED — no LICENSE/COPYING file in candidate (DEC-11) |
| Live provider verification | NOT_RUN — no authorized key |

Governing instruction artifacts supplied locally in `P001/` (no approved instructions repository URL or commit SHA was available; hashes recorded in `source/instructions_sha256.txt`):

| Instruction artifact | SHA-256 |
| --- | --- |
| `Project_26_EDMTIP_Revision_Manifest_v1.0.1.md` | `9b21259047ce49851319255268ba815f671729972f9de1eab601862ecb6fb277` |
| `Project_26_EDMTIP_Requirement_Coverage_Report_v1.0.1.csv` | `83f3c59be65fb6d9c2ba686a672f0ee6f5f9bce2c446c0d07f2544fd366265ce` |
| `Project_26_EDMTIP_Interactive_Application_Simulation_v1.1.html` | `6bab280ed09887f604f43a259cd21a5bbca20c967f779b6eb2106a1332494120` |
| Set 01 `SHA256SUMS` | `45fd2b51756a8c97999690fda1a0cfa1726c01577eae9ff05116b5f3c7671463` |
| Set 02 `SHA256SUMS` | `92ccede3219a2ae17b3f5d4c7c643d151f2123d4a2de6a0c8de4d95f5a997b51` |
| Set 03 `SHA256SUMS` | `78a57ba46e178573169f9fbbc9cc4a0c10925bcc96b7c7808d571c619e6efe31` |
| Set 04 `SHA256SUMS` | `713417a9c64ff56b6da2f8bab163a37ceb72ffb93e1f984d24ce36923451a314` |

Read during P00: Set 01 Product Bible / baseline and operating decisions / roadmap, Set 02 architecture and domain/AI/UI/connector contracts + `P00_Feeder.md`, Set 03 invariants/repository/security/UI-gap guardrails, Set 04 `P00_Validation.md` and execution/evidence templates, actual candidate source, tests, fixtures and Set 01 `AA008_Source_File_Inventory.csv`.

## 1. Ordered work-item results

### P00-W01 · R00-01 — Source provenance

**Status: BLOCKED** (verification performed; owner revision decision and license/publication rights unresolved).

- Inventory comparison: 49 inventory rows vs 49 candidate paths; raw Git blob bytes match **49/49** path, size and SHA-256; clean LF export matches **49/49**. No missing or extra paths. All Git modes are `100644`. See `P00_SOURCE_INVENTORY.md`, `source/AA008_source_manifest.csv`, `source/source_comparison.json`.
- Local Windows line-ending nuance recorded: `core.autocrlf=true` caused 41 text files to differ by CRLF only in a default `git archive`; no source normalization was applied. Tests ran on the byte-exact LF export.
- Generated/internal artifacts recorded separately: `frontend/package-lock.json`, binary guide PDF, historical `repomix-output.xml`. Repomix excluded the historical snapshot, binary PDF and lockfile with rationale in the manifest.
- Phase 2.3 delta: candidate contains 3 commits after `59efa99` (Phase 3 productization candidate). Backend decision logic unchanged; frontend UI, README and CORS defaults changed. This is an unverified Phase 3 candidate delta and is not adopted as accepted Phase 3 evidence.
- Local workspace HEAD delta vs candidate: README modified, Product Bible and historical Repomix removed; all code/test/config files byte-identical.
- **Fail conditions triggered by R00-01:** no LICENSE/COPYING file in candidate -> license/publication rights unresolved; owner revision/Phase 3 disposition not supplied. Adoption is held; DEC-01/IG-09 and DEC-11 are logged in the Customer Validation Queue.
- The supplied ZIP file itself was not present in the workspace; archive SHA-256 and ZIP comment were **REPORTED** by Set 01, not independently recomputed. The archive inventory was still verified against Git raw blobs.

### P00-W02 · R00-02 — Original workflow characterization

**Status: PASS (REPRODUCED + OBSERVED).**

- Existing suite: `33 passed, 1 warning` on candidate; `33 passed, 1 warning` on Phase 2.3 reference (same Python environment). See `logs/backend-pytest.log`, `logs/phase23-reference-pytest.log`, `logs/pytest-collect.log`.
- Live local API (`uvicorn` on `127.0.0.1:8000`, `LLM_API_KEY` unset): health 200; `/api/scenarios` returns 3 seeded scenarios; all 9 cases (3 seeded + 6 `ui_test_samples`) returned HTTP 200 with **5 agents**, explicit route, explanation containing selected route, and matching audit record in `/api/audit`. See `api/p00_api_runs.json`, `logs/api-characterization.log`.
- Routes exercised:
  - READY / `READY_CONTINUE`: seed `simple-schema`, seed `naming-mismatch`, sample `01`, sample `02`.
  - REVIEW_REQUIRED / `HUMAN_REVIEW`: seed `relationship-mismatch`, sample `04`, sample `05`.
  - BLOCKED / `REQUIRED_FIELD_RESOLUTION`: sample `03`, sample `06`.
- Baseline decision comparison: all 9 deterministic decision surfaces match Phase 2.3 `59efa99` exactly (`api/p00_baseline_comparison.json`, `all_decisions_identical: true`).
- Negative API checks: duplicate column names -> HTTP 422; relationship endpoint referencing an unknown table -> HTTP 422.
- Original UI (browser, fresh incognito profile, Vite dev server on `127.0.0.1:5173`; original UI captured, **no UI changes**):
  - READY flow: `ui/03_ready_desktop_1440x900.png`; Advanced & Audit with five agents, route `READY_CONTINUE`, LLM `not_configured` fallback, 9-node graph trace: `ui/04_ready_advanced_audit_desktop.png`.
  - REVIEW_REQUIRED flow: `ui/05_review_required_desktop_1440x900.png` (1 relationship issue, Needs human review).
  - BLOCKED flow: `ui/06_blocked_desktop_1440x900.png` (0% required coverage, Resolve required fields).
  - Viewports: desktop 1440x900, tablet 768x1024 (`ui/07_blocked_tablet_768x1024.png`, no horizontal overflow, scrollWidth 753), mobile 390x844 (`ui/08_blocked_mobile_390x844.png`, horizontal overflow scrollWidth 662 vs 390 -> nonblocking GAP-P00-01).
  - Error state: invalid JSON editor input disables Generate and shows error banner (`ui/09_invalid_json_error_desktop_1440x900.png`).
  - Browser-local storage observed: `crm-migration-recent-cases` holds 3 cases with READY / REVIEW_REQUIRED / BLOCKED statuses.
  - Browser console: only Vite connection and React DevTools development messages; no page errors.
- UI scope-drift check: P00 made no UI source changes; diff is `docs/` only. New UI work is out of P00 scope; original screen capture only.

### P00-W03 · R00-03 — Controlled LLM regression

**Status: PASS with live provider NOT_RUN.**

- Existing tests executed in clean candidate (`python -m pytest -q` in `backend/`): **33 passed**, exit 0, 1 Starlette/AnyIO deprecation warning. Coverage of contract includes:
  - provider timeout and HTTP 403 error mocked at the actual adapter `urllib.request.urlopen` boundary (`test_controlled_llm_provider_failure_uses_deterministic_fallback[...]`, `test_actual_llm_http_failure_preserves_decision_route_and_audit`);
  - malformed JSON content (`test_controlled_llm_rejects_malformed_json_content`);
  - 8 unexpected provider envelope structures (`test_controlled_llm_unexpected_provider_structure_falls_back[...]`);
  - missing API key without any provider request (`test_controlled_llm_missing_api_key_uses_fallback_without_request`);
  - over-length output rejection (3 cases); valid structured response acceptance; decision/route preservation under LLM success and fallback.
- Independent no-key evidence: live API runs (not only unit tests) with `LLM_API_KEY` unset returned `llm_trace.status=not_configured`, `llm_used=false`, `fallback_used=true`, `validation_status=not_attempted` on all 9 cases. All decisions stayed deterministic.
- Live provider call: **NOT_RUN**. No authorized key or written authorization existed; no network provider request was made. No "live verified" claim is made.
- Dependency observation: clean venv installed from `backend/requirements.txt` with Python 3.12.10; freeze in `logs/pip-freeze.txt` (fastapi 0.115.14, langgraph 1.3.5, pydantic 2.9.2, pytest 8.4.2, uvicorn 0.34.3; minor transitive drift vs Set 04 preparation freeze: langchain-core 1.9.6 vs 1.9.5, langsmith 0.18.1 vs 0.18.0). Frontend `npm ci` installed 26 packages and `npm run build` passed with Vite 8.4.1 (Node v20.20.0, npm 10.8.2). Logged as GAP-P00-02.

### P00-W04 · R00-04 — Inherited gap ledger and source manifest

**Status: Characterization PASS; adoption BLOCKED pending owner decision.**

- Inherited capabilities and owning phases recorded in `P00_INHERITED_GAP_LEDGER.csv`:
  - in-memory audit (`AUDIT_LOG`, latest 100, lost on restart, no tenant/project scope) -> P01 durable scoped audit;
  - browser-local cases/review decisions (`localStorage`, up to 12) -> P01/P04;
  - schema-only manual inputs, no connectors/snapshots -> P02–P03;
  - advisory-only execution, no destination writes or migration execution -> P08 zero-write export, P09 gated sandbox;
  - no reconciliation -> P10;
  - no authentication/authorization/RBAC/durable tenancy/enterprise security -> P01, verified P12;
  - bounded LLM explanation/fallback; optional semantic suggestions -> P05 with DEC-05 consent;
  - unverified Phase 3 candidate delta (`f2fc128`, `08cb46f`, `6a70681` after `59efa99`) -> owner decision P00.
- Observed nonblocking opportunities logged in canonical `docs/gap-analysis/GAP_REGISTER.csv`: GAP-P00-01 (mobile horizontal overflow at 390px), GAP-P00-02 (dependency pinning/reproducibility).
- Customer policy/owner questions logged in `docs/Customer_Validation_Queue/P00_Business_Questions.md`: revision/Phase 3 disposition, license/publication rights, live provider authorization, approved instructions SHA/discussion link.
- Source manifest published; Repomix regenerated sanitized and bounded. No Phase 3 adoption, no code changes, no next-phase work.
- New adoption commit comparison: evidence commit adds `docs/` only. Relative to candidate `6a70681`, runtime/source files are byte-identical; relative to local pre-existing HEAD `cf78e1d`, only documentation files differed before this evidence commit. Exact evidence/adoption commit SHA is reported in the handoff and Git log; tested runtime SHA remains `6a70681`.

## 2. Commands, environment and exit status

Environment: Windows 11, Git Bash (`git version 2.56.0.windows.2`), Python 3.12.10 (clean venv `p00-venv`), Node v20.20.0, npm 10.8.2, Repomix 1.19.0, Chromium (packaged local browser, incognito profile), date 2026-12-21.

| Step | Actual command (from project root unless noted) | Exit | Evidence |
| --- | --- | --- | --- |
| Clean candidate export + byte compare | `git -c core.autocrlf=false archive 6a70681 \| tar -x -C <temp>/p00-aa008-6a70681` then inventory SHA/size comparison | 0 | `logs/source-manifest.log`; 49/49 match |
| Python deps | `python -m venv <temp>/p00-venv`; `p00-venv/Scripts/python.exe -m pip install -r <candidate>/backend/requirements.txt`; `pip freeze` | 0 | `logs/pip-freeze.txt` |
| Backend tests (candidate) | `<candidate>/backend`: `p00-venv/Scripts/python.exe -m pytest -q` | 0 | `logs/backend-pytest.log` — 33 passed, 1 warning |
| Backend tests (Phase 2.3 reference) | `<reference>/backend`: same pytest command | 0 | `logs/phase23-reference-pytest.log` — 33 passed, 1 warning |
| Test collection list | `<candidate>/backend`: `python -m pytest --collect-only -q` | 0 | `logs/pytest-collect.log` — 33 tests |
| Frontend install/build | `<candidate>/frontend`: `npm ci --no-audit --no-fund`; `npm run build` | 0 | `logs/frontend-npm-ci.log`; `logs/frontend-build.log` — built in 168ms |
| Backend server | `<candidate>/backend`: `LLM_API_KEY= p00-venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` | running during checks | `logs/backend-server.log`; health `{"status":"ok"}` |
| Frontend server | `<candidate>/frontend`: `npx vite --host 127.0.0.1 --port 5173` | running during checks | `logs/frontend-server.log`; HTTP 200 |
| API characterization | `python docs/phase-evidence/P00/scripts/p00_api_characterize.py` | 0 | `logs/api-characterization.log`; `api/p00_api_runs.json` — 9/9 cases + 2 negative 422 |
| Phase 2.3 decision comparison | `python docs/phase-evidence/P00/scripts/p00_compare_baseline.py <tree> <out>` for `59efa99` and `6a70681`, then comparison | 0 | `api/p00_baseline_comparison.json` — 9/9 identical |
| Source manifest | `python docs/phase-evidence/P00/scripts/p00_source_manifest.py` | 0 | `source/source_comparison.json`; `source/AA008_source_manifest.csv` |
| Repomix | `<candidate>`: `npx --yes repomix@1.19.0 --style xml --output <docs>/phase-evidence/P00/repomix/repomix-output.xml --include ... --ignore ...` | 0 | `logs/repomix.log`; 46 files; no suspicious files |
| Browser journeys | Preview/browser interactions at 1440x900, 768x1024, 390x844; inspection via browser evaluate | n/a (observed) | `api/ui_characterization.json`; `ui/*.png` |

No Docker/Compose smoke, no deployed endpoint smoke, no live provider call, no external writes, and no customer-specific data were used. All sample data is synthetic (`example.test` addresses).

## 3. Requirement / validation summary

| Requirement | Validation | Result | Evidence class | Key evidence |
| --- | --- | --- | --- | --- |
| R00-01 | V00-01 | **BLOCKED** — revision/bytes verified; license/publication rights and owner revision decision unresolved | REPRODUCED + REPORTED | `P00_SOURCE_INVENTORY.md`, `source/source_comparison.json`, `source/AA008_source_manifest.csv` |
| R00-02 | V00-02 | **PASS** — all three routes, 5 agents, explanation, audit, same decisions as Phase 2.3 | REPRODUCED + OBSERVED | `api/p00_api_runs.json`, `api/p00_baseline_comparison.json`, `ui/*.png` |
| R00-03 | V00-03 | **PASS with live NOT_RUN** — 33/33 incl. mocked timeout/HTTP failure/malformed envelopes; no-key fallback observed live | REPRODUCED | `logs/backend-pytest.log`, `api/p00_api_runs.json` |
| R00-04 | V00-04 | **Characterization complete; adoption BLOCKED** — inherited gaps/owning phases recorded, manifest/Repomix published, no Phase 3 adoption | REPRODUCED + OBSERVED | `P00_INHERITED_GAP_LEDGER.csv`, `GAP_REGISTER.csv`, `P00_BASELINE_REPORT.md` |

Full row-level results: `validation/P00_VALIDATION_RESULTS.csv`.

## 4. Known limitations / NOT_RUN

- **BLOCKED — owner inputs:** approved instructions repository URL + SHA, phase discussion URL, decision IDs/resolutions, owner/reviewer identity and approval link were not supplied; supplied local instruction set hashes are recorded instead.
- **BLOCKED — R00-01 fail conditions:** no license file; publication rights unresolved; owner revision/Phase 3 disposition pending. Adoption of the candidate is held.
- **NOT_RUN — live LLM provider:** no authorized key; deterministic fallback verified separately. No live success claim.
- **NOT_RUN — Docker Compose / deployed endpoints / production qualification:** out of P00 local baseline scope; not executed.
- **REPORTED only — supplied ZIP archive SHA-256 and ZIP comment:** archive file absent from workspace; inventory was verified against Git blobs.
- **Observed nonblocking:** mobile 390px horizontal overflow (GAP-P00-01); dependency range resolution drift (GAP-P00-02).
- **No acceptance claim:** technical evidence submission does not record phase acceptance, does not approve Phase 3, and does not authorize P01 or any production release. Owner records outcome and separate next-phase authorization.
