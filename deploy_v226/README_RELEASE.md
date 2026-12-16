> DEV2.1.1 candidate: see ../README_V226_DEV2_1_1.md. The workflow and candidate compose now use `v226-dev2.1.1`, TEXT remains off by default, and no promotion has been performed. The DEV2.1 metrics below are historical.

# v226 DEV2.1 release candidate — 14/12/2026

Base: garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0

GPU evidence: DEV2.1 Control 11/12 new TEXT, Legacy 11/12, Contrastive 11/12; known regression 22/22 in Assist, 8 CALC fast-path activations. No independent holdout. All CPU gates and native hook passed in Colab T4. Default release = Control (guard, TEXT off, planner off). No changes to inference source relative to the tested three ZIPs.

## 1. Build candidate
Overlay this ZIP onto the existing GitHub repository, including hidden `.github/`. Commit all intended files; no weights or credentials. Actions → AI4Industry v226 DEV2.1 Release Candidate → Run workflow → enable publish_candidate. Existing secrets DOCKERHUB_USERNAME and DOCKERHUB_TOKEN are required. The workflow builds from the pinned image, verifies dependencies, assets, native CPU routing, then pushes `garnacho29s6/ai4industry:v226-dev2.1`. Do not rerun with the same release tag after changing source; use a new version tag. No latest update at this point.

## 2. Smoke candidate on NVIDIA host
On a host with NVIDIA Container Toolkit and sufficient VRAM/disk (prefer A30):

```bash
docker compose -f deploy_v226/docker-compose.candidate.yml pull
docker compose -f deploy_v226/docker-compose.candidate.yml up -d
python3 deploy_v226/smoke.py --cases deploy_v226/regression22.jsonl --out candidate-smoke.json
docker compose -f deploy_v226/docker-compose.candidate.yml logs --tail 100
```

Check all 26 rows correct (4 smoke + 22 known regression), ready, static assets, and CALC solver_rule for 8 diagnostic cases. This is not a blind benchmark. Tests and keys remain outside Docker runtime. Do not promote on failure. Stop with `docker compose -f deploy_v226/docker-compose.candidate.yml down`.

## 3. Promote only the tested digest
Log in to Docker Hub (no token in source). Inspect `docker buildx imagetools inspect garnacho29s6/ai4industry:v226-dev2.1` and verify it matches the digest tested. Then:

```bash
docker buildx imagetools create --tag garnacho29s6/ai4industry:latest garnacho29s6/ai4industry@sha256:REPLACE_WITH_TESTED_DIGEST
docker buildx imagetools inspect garnacho29s6/ai4industry:latest
```

Send `garnacho29s6/ai4industry:latest` to the teacher only after confirming publication. The candidate version is a rollback point (record its digest too). If teacher needs Compose, send docker-compose.latest.yml (rename docker-compose.yml). To update a running service: `docker compose pull && docker compose up -d` (pull alone does not recreate a container). If BTC requires a fixed digest instead, provide the actual tested digest. No build/push performed in assistant environment; CI and GPU smoke pending. Verify permissions to redistribute course/model assets before publication.
