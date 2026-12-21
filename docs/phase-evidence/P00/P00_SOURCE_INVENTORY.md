# P00 source inventory and provenance (R00-01 / V00-01)

Prepared 2026-12-21. All values below are observed from the local Git repository and the supplied Set 01 inventory. The supplied ZIP file itself was not present in this workspace, so the archive SHA-256 and ZIP comment were not independently recomputed; the Set 01 per-file inventory was used for the byte comparison.

| Field | Value |
| --- | --- |
| Source repository | `https://github.com/abhay-coder-infocreon/AA008-CRM-Data-Migration-Mapping-Intelligence` |
| Pinned candidate commit | `6a70681e9390c8b7a0c9784db7b9ed798716dcb5` |
| Candidate tree SHA | `4548fbfe1b23427eb77a0a58df74aba830d8ec6b` |
| Commit subject / author date | `Document final demo and portfolio package` / 2026-12-15T12:54:15+05:30 |
| Phase 2.3 regression reference | `59efa996d47ada21d2348636c967cc1f780ae8ca` (tree `72e3dec9d5830fb25863d7999063db1eb7e2efea`) |
| Local workspace HEAD | `cf78e1d14b0a68a57a32fe0d0de911b37e407d2d` (3 local commits ahead of candidate) |
| Files in candidate | 49 tracked files, all mode `100644`, no symlinks or submodules |
| Archive inventory rows | 49 |
| Inventory vs Git raw blobs | 49/49 path, byte-size and SHA-256 match, 0 mismatches |
| Clean `git archive` export (`core.autocrlf=false`) vs Git blobs | 49/49 match, 0 mismatches |
| Inventory vs default Windows export (`core.autocrlf=true`) | 41 text files differ only by CRLF/LF line endings (not source content) |
| License / publication rights | **NO LICENSE or COPYING file in the candidate tree — UNRESOLVED** |
| ZIP comment / archive SHA-256 | REPORTED in Set 01 (`39bac161ea44d8dff8a8513b82d9f2acffb110756a61b1dcc9dbd3a946754ef0`); not independently recomputed |

## W01 observations

1. The supplied Set 01 inventory (`AA008_Source_File_Inventory.csv`) contains 49 paths. Every raw Git blob at `6a70681` matches its byte count and SHA-256. The working-tree checkout on this Windows machine has `core.autocrlf=true`, so `git archive 6a70681` without a setting change produced CRLF bytes for 41 text files. Running `git -C ... archive` with `core.autocrlf=false` produced an export that matches all 49 hashes exactly. The candidate source used for P00 tests is that clean LF export.
2. All candidate entries are regular files (`100644`); no executable bit, symlink or submodule differs.
3. Generated/derived artifacts in the candidate: `frontend/package-lock.json` (dependency lockfile), `project_guide/CRM_Migration_Mapping_Intelligence_Guide.pdf` (binary guide), and `repomix-output.xml` (historical nested Phase 2.3/Phase 3 snapshot). They are recorded in the manifest with separate include/exclude reasons. No normalization was applied to source files.
4. The candidate contains three commits after the Phase 2.3 reference `59efa99`: `f2fc128 Productize CRM migration workspace`, `08cb46f Document Phase 3 portfolio validation`, `6a70681 Document final demo and portfolio package`. Diff `59efa99..6a70681` changes 7 files: `README.md`, `backend/app/main.py` (CORS default origins expanded to localhost/127.0.0.1 ports 5173 and 4173), `frontend/index.html` (title), `frontend/src/App.tsx`, `frontend/src/api.ts` (API base uses `window.location.hostname`, adds scenarios endpoint), `frontend/src/styles.css`, and `repomix-output.xml`. Backend agents, orchestrator, LLM service, schemas, routes and tests are unchanged. This is an unverified Phase 3 candidate delta; adopting it requires explicit owner disposition (IG-09 / DEC-01) and must not be treated as accepted Phase 3 evidence (R00-04).
5. Local workspace HEAD `cf78e1d` differs from the candidate only in non-code documentation: it deletes the Product Bible and `repomix-output.xml`, and modifies `README.md`. All backend, frontend, configuration and test files are byte-identical to the candidate. P00 made no changes to original source code.

## Files

- `source/AA008_source_manifest.csv` — every candidate path with bytes, SHA-256, Git mode, blob SHA-1, inventory/export match flags, Repomix inclusion and rationale, tested commit.
- `source/source_comparison.json` — machine-readable comparison with tree SHAs, local HEAD delta, Phase 2.3 delta and Repomix hash.
- `source/instructions_sha256.txt` — SHA-256 of the supplied Set 01–04 instruction artifacts (no approved instructions repository URL/SHA was supplied).
- `logs/source-manifest.log` — command output (exit 0).
- `repomix/repomix-output.xml` — fresh sanitized bounded Repomix of the pinned candidate (46 files, 47,672 tokens, 206,079 chars, SHA-256 `324916d0657f519343c91ca9314dfce1bea5e2caba5e36cd878598be04ae2b17`), generated with `repomix@1.19.0`; security check: no suspicious files detected. Excluded: historical `repomix-output.xml`, binary PDF guide, `frontend/package-lock.json` (default lockfile exclusion; verified separately by SHA and `npm ci`).

## Decision needed

**Owner decision (DEC-01 / IG-09):** approve the exact adoptable revision and separately state the disposition of the Phase 3 candidate delta. **Publication rights (DEC-11):** no license file exists in the candidate, so public-repo publication rights are unresolved. R00-01 fails while these remain unresolved. No source edits or adoption commit were made.
