DEV3.4.2 host-only QA patch
Apply to an extracted DEV3.4.1 source directory (SHA256 of original ZIP: 526bf241e6cc758eb5af51734e97cbbe9fe7eee9cf8ae1960c7c68ef86718cdd). Replace the two existing files and add the two new files at the same relative paths. No model/runtime changes.
From source root: python tools/verify_source.py; python tests/dev34/test_gold341.py; python tests/dev34/rescore341.py --report /path/to/v226-dev341-trial-20261215-090423.zip --out /path/to/new-output-dir
This patch fixes compact host fixture keys and rejects invalid non-null keys. The GPU runner checks every key before starting the GPU server. Do not rerun GPU for the uploaded report. The original GPU report is preserved. No release promotion.
