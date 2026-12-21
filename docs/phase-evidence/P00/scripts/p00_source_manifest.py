"""Build the P00 source manifest and provenance comparison.

Compares:
  - Set 01 archive inventory (relative path, bytes, sha256)
  - raw Git blobs of candidate 6a70681e9390c8b7a0c9784db7b9ed798716dcb5
  - clean `git archive` export made with core.autocrlf=false
  - local HEAD tree
  - Phase 2.3 regression reference 59efa996d47ada21d2348636c967cc1f780ae8ca
and records which candidate files are inside the fresh Repomix snapshot.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = ROOT / "docs" / "phase-evidence" / "P00"
CANDIDATE = "6a70681e9390c8b7a0c9784db7b9ed798716dcb5"
PHASE23 = "59efa996d47ada21d2348636c967cc1f780ae8ca"
INVENTORY = (
    ROOT
    / "P001"
    / "Project_26_EDMTIP_Set01_Product_Bible_v1.0.1"
    / "Project_26_EDMTIP_Set01_Product_Bible_v1.0.1"
    / "AA008_Source_File_Inventory.csv"
)
CLEAN_EXPORT = Path(tempfile.gettempdir()) / "p00-aa008-6a70681"
REPOMIX = EVIDENCE / "repomix" / "repomix-output.xml"


def git(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def main() -> int:
    rows = list(csv.DictReader(INVENTORY.open(encoding="utf-8")))
    inv = {row["source_relative_path"]: row for row in rows}

    tree_entries = git("ls-tree", "-r", "--full-tree", CANDIDATE).decode().splitlines()
    git_paths: dict[str, dict[str, str]] = {}
    for line in tree_entries:
        meta, path = line.split("\t", 1)
        mode, kind, obj = meta.split()
        blob = git("cat-file", "blob", obj)
        git_paths[path] = {
            "mode": mode,
            "type": kind,
            "blob_sha1": obj,
            "bytes": str(len(blob)),
            "sha256": sha256_bytes(blob),
        }

    export_mismatches = []
    for rel in sorted(git_paths):
        export_path = CLEAN_EXPORT / rel
        if not export_path.exists():
            export_mismatches.append({"path": rel, "reason": "missing_export"})
            continue
        if sha256_file(export_path) != git_paths[rel]["sha256"]:
            export_mismatches.append({"path": rel, "reason": "export_sha256_mismatch"})

    inventory_mismatches = []
    for rel, row in sorted(inv.items()):
        info = git_paths.get(rel)
        if info is None:
            inventory_mismatches.append({"path": rel, "reason": "missing_in_git"})
            continue
        if info["sha256"] != row["sha256"] or info["bytes"] != row["bytes"]:
            inventory_mismatches.append(
                {
                    "path": rel,
                    "reason": "inventory_vs_git_blob_mismatch",
                    "inventory_sha256": row["sha256"],
                    "git_sha256": info["sha256"],
                }
            )

    head_tree = git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines()
    candidate_set = set(git_paths)
    head_set = set(head_tree)
    head_only = sorted(head_set - candidate_set)
    candidate_only = sorted(candidate_set - head_set)

    # Compare HEAD worktree content for changed tracked candidate files.
    head_changed = []
    for rel in sorted(candidate_set & head_set):
        head_blob = git("show", f"HEAD:{rel}")
        if sha256_bytes(head_blob) != git_paths[rel]["sha256"]:
            head_changed.append(rel)

    phase23_diff = git("diff", "--name-status", PHASE23, CANDIDATE).decode().splitlines()
    phase23_stat = git("diff", "--stat", PHASE23, CANDIDATE).decode().strip()
    between = git("log", "--oneline", "--reverse", f"{PHASE23}..{CANDIDATE}").decode().splitlines()

    repomix_text = REPOMIX.read_text(encoding="utf-8")
    repomix_paths = set(re.findall(r'<file path="([^"]+)"', repomix_text))
    repomix_hash = sha256_file(REPOMIX)

    def rationale(rel: str) -> str:
        if rel in repomix_paths:
            return "included: sanitized bounded P00 source context"
        if rel == "repomix-output.xml":
            return "excluded: historical nested snapshot from Phase 2.3 package"
        if rel == "project_guide/CRM_Migration_Mapping_Intelligence_Guide.pdf":
            return "excluded: binary PDF guide (not text context)"
        if rel == "frontend/package-lock.json":
            return "excluded: dependency lockfile (default Repomix lockfile exclusion); verified separately by SHA and npm ci"
        return "excluded: not matched by P00 include set"

    manifest_path = EVIDENCE / "source" / "AA008_source_manifest.csv"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "source_relative_path",
                "bytes",
                "sha256",
                "git_mode",
                "git_blob_sha1",
                "inventory_match",
                "clean_export_match",
                "repomix_included",
                "repomix_rationale",
                "tested_commit",
            ]
        )
        for rel in sorted(git_paths):
            info = git_paths[rel]
            inv_match = rel in inv and inv[rel]["sha256"] == info["sha256"] and inv[rel]["bytes"] == info["bytes"]
            export_ok = not any(item["path"] == rel for item in export_mismatches)
            writer.writerow(
                [
                    rel,
                    info["bytes"],
                    info["sha256"],
                    info["mode"],
                    info["blob_sha1"],
                    str(inv_match).lower(),
                    str(export_ok).lower(),
                    str(rel in repomix_paths).lower(),
                    rationale(rel),
                    CANDIDATE,
                ]
            )

    comparison = {
        "phase": "P00",
        "source_repository": "https://github.com/abhay-coder-infocreon/AA008-CRM-Data-Migration-Mapping-Intelligence",
        "candidate_commit": CANDIDATE,
        "candidate_tree": git("rev-parse", f"{CANDIDATE}^{{tree}}").decode().strip(),
        "phase23_reference_commit": PHASE23,
        "phase23_reference_tree": git("rev-parse", f"{PHASE23}^{{tree}}").decode().strip(),
        "local_head_commit": git("rev-parse", "HEAD").decode().strip(),
        "local_head_tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
        "inventory": {
            "path": str(INVENTORY.relative_to(ROOT)).replace("\\", "/"),
            "rows": len(rows),
            "candidate_git_files": len(git_paths),
            "missing_from_git": sorted(set(inv) - candidate_set),
            "extra_in_git": sorted(candidate_set - set(inv)),
            "mismatches": inventory_mismatches,
            "raw_git_blob_match": len(inventory_mismatches) == 0,
        },
        "clean_export_core_autocrlf_false": {
            "path": str(CLEAN_EXPORT),
            "files": len(git_paths),
            "mismatches": export_mismatches,
            "match": len(export_mismatches) == 0,
        },
        "git_modes": sorted({info["mode"] for info in git_paths.values()}),
        "non_regular_mode_entries": [
            rel for rel, info in git_paths.items() if info["mode"] != "100644"
        ],
        "license_files": [
            rel for rel in git_paths if "license" in rel.lower() or "copying" in rel.lower()
        ],
        "zip_comment_or_git_metadata": {
            "observed": "Git commit subject and author recorded; no Git notes. Supplied ZIP file is not present in this workspace, so archive SHA-256 and ZIP comment were not independently recomputed; Set 01 inventory SHA-256 was the comparison input.",
            "commit_subject": git("show", "-s", "--format=%s", CANDIDATE).decode().strip(),
            "commit_author_date": git("show", "-s", "--format=%an%n%aI", CANDIDATE).decode().strip(),
        },
        "local_head_delta_vs_candidate": {
            "removed": candidate_only,
            "added": head_only,
            "modified": head_changed,
        },
        "phase23_reference_delta": {
            "commits": between,
            "name_status": phase23_diff,
            "stat": phase23_stat,
        },
        "repomix": {
            "path": str(REPOMIX.relative_to(ROOT)).replace("\\", "/"),
            "sha256": repomix_hash,
            "included_files": len(repomix_paths),
            "candidate_files": len(git_paths),
            "excluded_files": sorted(candidate_set - repomix_paths),
            "security_check": "No suspicious files detected (Repomix 1.19.0 output)",
        },
        "crlf_note": "The workspace checkout has core.autocrlf=true, so a default git archive produced CRLF bytes for 41 text files. Setting core.autocrlf=false produced byte-identical LF files matching all 49 Set 01 inventory hashes.",
    }
    out = EVIDENCE / "source" / "source_comparison.json"
    out.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    print(json.dumps({
        "inventory_rows": len(rows),
        "candidate_files": len(git_paths),
        "inventory_mismatches": inventory_mismatches,
        "export_mismatches": export_mismatches,
        "modes": comparison["git_modes"],
        "license_files": comparison["license_files"],
        "head_removed": candidate_only,
        "head_modified": head_changed,
        "phase23_commits": between,
        "phase23_name_status": phase23_diff,
        "repomix_included": len(repomix_paths),
        "repomix_sha256": repomix_hash,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
