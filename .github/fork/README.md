# Fork migration and publication checks

Published Alembic revision identifiers and ancestry must remain stable. The
backend sync merges upstream commits and adds a merge revision when upstream
and the fork have independent migration heads. It never re-parents an existing
revision. Databases on either parent branch execute the missing branch before
crossing the merge point.

`migration_history.py` compares migration syntax trees, ignoring comments and
docstrings. Removing a published revision or changing its parents always fails.
Changing executable code in a published revision requires an explicit repair.
The sync checks against its starting commit; image publication also checks
against the actual migration files inside the previous published image.

## When upstream changes an applied bundle

1. Merge upstream into `feat/request-logs` locally and run
   `python3 .github/fork/migration_history.py merge` to join independent heads.
2. Add a new guarded repair revision after the resulting head. It must deliver
   the skipped schema or data changes on existing installations and preserve
   objects and values already present on fresh installations.
3. Run `python3 .github/fork/migration_history.py check --previous-dir PATH`,
   where `PATH` contains the baseline migration files. A changed revision's error
   includes its semantic fingerprint.
4. Record that fingerprint, the new `repair_revision`, and a review `reason` in
   `migration_repairs.json`, keyed by the changed upstream revision ID. The repair
   must be absent from the baseline and follow every baseline head. Updating a
   fingerprint alone cannot approve a repair that was already applied.
5. Add regression tests, run `make lint` and `make test`, then push normally.

The approval records a reviewed change; it does not generate or execute repair
SQL. Future edits to the same bundle produce another fingerprint and need
another pending repair revision.

The v2.3.1 instance lookup index repair is revision `e61f4c2a9b70`, after
the fork merge `c30524955077`. It adds missing `cluster_id` and `model_id`
indexes on `model_instances` for databases that already applied the bundle.
Existing indexes with the lookup column first are preserved, including
composite foreign-key indexes on MySQL/OceanBase. Downgrading the repair keeps
these bundle-owned indexes; the v2.3.1 bundle handles their removal.

Upstream re-parented the benchmark monitoring revision `f8c4a291bd65` after the
fork had published it, first onto the KV transfer revision `921586f4a09b` and
then onto `4c8a91e2f30b`. The fork keeps its published parent `c8d3e6f1a902`;
the upstream chain is a sibling branch joined by the fork merges `81c822c64a32`
and `df313c7457ea`. The revisions are guarded, so either order yields the same
schema. Keep the fork's version of that file when merging.

The v2.4.0 bundle `b6e37a509d24` keeps growing upstream after the fork applied
it. Its repair `8d1e4a6b2c73` runs the bundle's guarded `upgrade()` again from
the bundle file. When upstream changes the bundle again, add another repair the
same way and record its fingerprint.

Upstream's bundle gave `model_usage_details.status_code` a two-valued meaning
(200 success, 500 otherwise). The fork's request log keeps the full HTTP status
in `http_status`. Revision `3f9b2d7c1e05` moves existing values there and
collapses `status_code`, before the bundle repair backfills NULL outcomes. The
request-log API still returns the full status as `status_code`.

Migration regression checks exercise upgrades and inspect the resulting schema,
rather than assuming a fixed number of revisions between a release and `head`.

## Image gate

The image workflow pins the previous `:dev` digest, builds and loads a local
candidate, and runs `verify_image_upgrade.py` before pushing any image tag.
It verifies both the previous image and a pinned September 29 canary digest,
also retained by `:dev-95a314d`, so databases from before the deployment-history
bundle changes remain covered. Keep the canary tag available in GHCR.

For each baseline, the gate creates a disposable PostgreSQL database, migrates
it with the baseline image, saves a deployment, upgrades it with the candidate,
and checks that the deployment survives. It also executes a read of every
application table and compares the upgraded schema with a fresh candidate
database, including columns, defaults, indexes, uniqueness and foreign keys.
Temporary containers, their volumes and the network are removed on failure
and success. No deployment database is accessed.

Run the gate manually with Docker available:

```sh
python3 .github/fork/verify_image_upgrade.py \
  --candidate local-candidate:dev \
  --previous ghcr.io/declaudecloud/gpustack@sha256:BASELINE_DIGEST \
  --previous ghcr.io/declaudecloud/gpustack:dev-95a314d
```

Publication fails if the registry's `:dev` baseline changes during verification.
Rerun the workflow to verify against that new baseline. Schema coverage uses
PostgreSQL; supported compatible databases still require portable migration
DDL and their existing unit checks. Arbitrary production data transformations
need focused regression tests in addition to the deployment canary.

## Explicit GGUF VRAM reservation

For a GGUF deployment with exactly one manually selected GPU, set the model's
**environment variable** `GPUSTACK_MODEL_VRAM_CLAIM` to a positive integer in
bytes. For example, `96636764160` reserves 90 GiB. The full-offload scheduler
uses that reservation for both discrete and unified-memory GPUs. RAM retains
its calculated estimate, and available-memory checks still apply. Automatic GPU
selection and multi-GPU overrides are rejected.

This controls the scheduler's reservation, not the inference process's memory
use. Keep the backend arguments needed for the model's actual memory layout;
loading can still fail if those arguments exceed physical memory. Partial and
CPU offload estimates remain calculated. `GPUSTACK_SKIP_MODEL_EVALUATION` does
not replace this scheduler reservation setting.

Update the server image and restart the deployment to schedule it again. Workers
do not need the fork image for this scheduler change.
