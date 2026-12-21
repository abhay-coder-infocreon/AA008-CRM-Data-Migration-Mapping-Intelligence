# P00 evidence index

Start with `P00_BASELINE_REPORT.md`. Status: evidence submitted; acceptance not claimed; P00 closure **BLOCKED** on owner revision/Phase 3 disposition and license/publication rights (see `docs/Customer_Validation_Queue/P00_Business_Questions.md`).

| Path | Content |
| --- | --- |
| `P00_BASELINE_REPORT.md` | Phase report: W01–W04, R/V results, commands, environment, exits, limitations |
| `P00_SOURCE_INVENTORY.md` | R00-01 provenance, archive/Git comparison, Phase 2.3 delta, license finding |
| `P00_API_AND_DECISION_CONTRACT.md` | API, deterministic decision, route, LLM and audit contract |
| `P00_INHERITED_GAP_LEDGER.csv` | Inherited capabilities, risks and owning phases (IG-01..IG-09) |
| `validation/P00_VALIDATION_RESULTS.csv` | Row-level R/V results with evidence class |
| `source/AA008_source_manifest.csv` | 49-file candidate manifest with hashes, modes, Repomix inclusion |
| `source/source_comparison.json` | Machine-readable provenance and tree comparisons |
| `source/instructions_sha256.txt` | Hashes of supplied local instruction artifacts |
| `api/p00_api_runs.json` | Live local API results for 9 cases + negative input checks |
| `api/p00_baseline_comparison.json` | Deterministic decision comparison vs Phase 2.3 reference (9/9 identical) |
| `api/ui_characterization.json` | Browser journey observations, viewport and localStorage facts |
| `api/requests/` | Synthetic request fixtures used for API/UI runs |
| `ui/*.png` | Original UI screenshots (READY / REVIEW_REQUIRED / BLOCKED / audit / viewports / error) |
| `logs/` | Actual test, build, server, dependency, manifest and Repomix logs |
| `repomix/repomix-output.xml` | Fresh sanitized bounded Repomix (46 files, SHA-256 `324916d0657f519343c91ca9314dfce1bea5e2caba5e36cd878598be04ae2b17`) |
| `scripts/` | Reproducible characterization and manifest scripts used for P00 |
| `P00_EVIDENCE_MANIFEST.csv` / `SHA256SUMS` | Hashes of evidence files (generated before commit) |

Canonical gap register: `docs/gap-analysis/GAP_REGISTER.csv`. Customer/owner questions: `docs/Customer_Validation_Queue/P00_Business_Questions.md`. Repository linkage: `docs/REPO_LINKAGE.md`.
