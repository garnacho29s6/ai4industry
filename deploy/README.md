# AI4Industry — Docker Hub release · port 9010

**Build kit only, not a published image.** Uses v224 Header-First Type Lock + v218 Input Studio, FTReady + FT3 Epoch 2, v215_balanced, NF4-FP16, fixed512 and explicit-format TII advisory / legacy strict guard. v225 adds scoped textbook taxonomy; checkpoint and existing solver/profile preserved. BTC receives only the final `docker-compose.yml` (and `slide.pdf` separately). No `build:`, volumes, Drive paths, `.env`, secrets, extra commands or runtime downloads in submission.

## 1. Prerequisites
- A Linux amd64 Docker build host (or Docker capable of targeting amd64), Python >=3.11 with the FTReady CPU verification dependencies, curl and gzip; ample disk and internet for the build and registry push.
- Verified extracted FTReady runtime with `models/` and `indexes/` already prepared, and FT3 `epoch_2/` including `ft_metadata.json`. Use the exact files from the benchmark. Source does not include these weights. Existing stage gate rejects changed runtime/adapter/overlay and unresolved parameter count.
- A Docker Hub repository accessible to BTC without an extra login (public only if redistribution is permitted; otherwise arrange registry credentials with BTC). Do not publish credentials, training data or benchmark sets. Verify rights to redistribute all packaged materials including course assets and model weights.
- Confirm BTC NVIDIA driver >=580 for current CUDA 13 wheel family, Compose GPU reservations, NVIDIA Container Toolkit, and assigned GPU ID if applicable. Current Dockerfile dependency versions are inherited from v218 and not rebuilt/tested in this environment. Do not change torch/CUDA silently; retest if necessary.

## 2. Build
From source root, replace values with your actual locations:
```bash
IMAGE='your-dockerhub-user/ai4industry:v225-ft3e2'
bash deploy/build.sh "$IMAGE" /path/to/FTReady /path/to/epoch_2 /path/to/new-docker-context
```
This downloads browser OCR assets at build preparation time, verifies resources, stages only production files and builds linux/amd64. Staging path must not exist. It contains large model files; keep out of Git.

## 3. Test on an NVIDIA GPU machine
```bash
docker compose -f deploy/docker-compose.local.yml up -d --pull never
python3 deploy/smoke.py
docker compose -f deploy/docker-compose.local.yml logs --tail 100
docker compose -f deploy/docker-compose.local.yml down
```
Open `http://localhost:9010/` locally; on the real domain use HTTPS for clipboard features. Paste a screenshot and confirm Tesseract recognizes it without external network requests. In browser network inspector check that `/api/text` contains only raw text. Test cold boot, multiple consecutive requests, accuracy and latency on the actual L40S. The synthetic smoke is not a benchmark. For external official samples, `python3 deploy/smoke.py --cases /path/to/AI4Industry_Official10_HTTP.jsonl`; never copy that evaluation file into the image. Scores canonical answers, checks human-display agreement, and writes docker_test_results.json.

## 4. Publish and generate submission file
```bash
docker login
bash deploy/publish.sh "$IMAGE"
```
Generates `deploy/docker-compose.yml` pinned to the pushed digest. Optionally set `AI4I_GPU_ID` only if BTC assigns a GPU device ID; by default requests one GPU. Do not use the example template as a submission.

## 5. Rehearse BTC command on a clean machine
Copy just the final compose file to an empty directory and run the actual BTC command:
```bash
docker-compose up -d
```
(or `docker compose up -d` on modern installations). No special overrides should be necessary. Verify host port 9010 and `/health/ready` and use the browser over BTC's domain. Pulling image needs registry connectivity; subsequent inference and OCR resources are local to the deployment. Submit the digest-pinned compose after the clean-host rehearsal. If BTC requires private repository credentials or offline pull, agree on that before submitting.

Note: Server parameter audit does not count browser Tesseract; confirm contest counting policy. The source kit does not contain benchmark Bank600 or its answer keys. No GPU build/push or real inference was performed in the assistant environment.
