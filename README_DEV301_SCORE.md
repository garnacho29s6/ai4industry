# DEV3.0.1 QA scorer patch (host only)
Apply to the extracted DEV3.0 source (original SHA256 460c2595fc70617ce5ce7cdd885bd2a25a820908bf7bb04c92fff8c9550cae79). Replace tools/run_dev30_gpu.py and add the two tests/dev30 scripts. No production overlay, model, gold, fixture, gate threshold or source manifest changes.

The API's true/false display symbols Đ/S must normalize to A/B for the explicit A. Đúng / B. Sai format. Still require valid=true and agreement with canonical_answer. The old scorer accepted full Đúng/Sai but not short display symbols.

From the source root:

    python tools/verify_source.py
    python tests/dev30/test_score30.py
    python tests/dev30/rescore30.py --report /path/to/v226-dev30-shadow-20261215-063653.zip --out /path/to/new-rescore-directory

The rescore verifies the case digest and every row's raw question hash and gold label against the source case builder. No new inference. The original report remains unchanged. A passing rescored gate is not production promotion or independent evaluation. No GPU rerun is needed for the supplied report. If using the patched runner for a new GPU run, rebuild the source archive and update both the source and runner hashes in the notebook; do not reuse old expected hashes.
