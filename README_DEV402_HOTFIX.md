# DEV4.0.2 — Independent textbook crop binding

DEV4.0.1 real Colab run stopped before server startup: 1630/1630 text blocks matched, but 21/23 reviewed figures bound and source_crop_bindings was empty. The actual release manifest entries for the missing figures were not included in that report.

Reproduced a plausible rejection on a synthetic FTReady-shaped manifest: valid same-figure whole-image paths can coexist with reviewed region crops, and the former blanket same-name rejection prevented a legitimate textbook crop proof. The new path validates actual bytes of related manifest entries, rejects known region identity/hash conflicts, checks exact runtime figure/caption blocks and independently pinned PDF crop/source/relationship hashes. A coexisting whole-figure asset is never asserted to be the same reviewed crop or used as evidence. No arbitrary user image matching is enabled. Per-figure rejection reasons are emitted.

No checkpoint, production manifest, answer key, time budget, or full QA quality gate changed. Added optional --binding-only (not a GPU benchmark pass). Notebook defaults to cache-only reuse to avoid silently pulling the base again; set ALLOW_BASE_PULL=True only if cache is actually absent. CPU tests use synthetic manifests, not the real FTReady image.
