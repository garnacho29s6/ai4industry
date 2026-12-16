# AI4Industry v2.26 FINAL — BTC input candidate (BTC6)

**Candidate, not the frozen submission.** Original source and released image are the rollback baseline. This is an input-only patch: no checkpoint, model, solver, RAG, guard mode, formula or evidence changes. It has not been built in Docker or tested on GPU in the patch preparation environment.

## What changed

- `overlay/sample_parser.py`: BTC multiline grammar. `Câu hỏi:` and `Đáp án:` are structural metadata. Known type markers at the start, before or after the question prefix, are recognized in `()`, `[]`, `{}`, fullwidth brackets, `【】`, `〈〉`, `<>`, on a separate line or explicit colon prefix. No type marker defaults to `single_choice`. Explicit type wins over words inside the question. Preserve the stem and options (NFC, line endings and boundary whitespace only); order by literal labels for new clipboard input. New SC/MA requires exactly A–D; TF supports AB or ABCD, or a statement without choices (explicit TF only; fixed A=Đúng/B=Sai internal domain); no guessing missing labels or answers. Unrecognized explicit type-like metadata such as `[Chọn 2 đáp án]` rejects instead of losing the exact cardinality. Legacy exact benchmark header and legacy inline quick-mode preserve their old behavior. The existing native FTReady adapter still uses its safe placeholder template internally to construct native metadata; no fake `Câu 1...` question is generated for BTC input. Existing native TII guard/validator and fallback stay enabled. Request-local parsed record reuse for exact original raw; no persistent question cache.
- `image_app/service.py`: existing `/api/text` accepts the same `{raw}` payload; performs input parsing before solving and includes `parsed` in response for structured input. `/api/parse` returns the same structure for BTC. Malformed structured input produces 422 before model execution. Legacy raw flows retain old API fallback. The final service receives original raw, not a rewritten text question.
- `image_app/web/{index.html,app.js,style.css}`: minimal text-only Quick Solve. No Tesseract/CodeMirror load, OCR confidence, Math Assist, OCR review, two-column image controls or keyboard conflict. Paste replaces previous question and sends one request, with opt-out switch; busy gate prevents duplicate or overlapping requests. Show large answer, type, route/latency, labeled options. No automatic retries. Old OCR assets remain on disk in parent to avoid touching pinned runtime/smoke contracts.

## Apply and test

Extract patch ZIP **over the root of a COPY** of `AI4Industry_v226_FINAL_FROZEN_Source(1).zip`. Preserve original ZIP and image. Do not treat the historical `deploy_final/release_record.json` as candidate results. The updated source/production manifest verifies candidate bytes; original tested source hash is parent provenance, not a new benchmark claim.

```bash
python3 deploy_final/verify_frozen_source.py
python3 deploy_final/verify_final.py
python3 tools/verify_source.py
PYTHONPATH=overlay:image_app python3 tests/test_btc_input.py
```

Optional Chromium DOM test (Playwright + Chromium required): `python3 tests/test_btc_browser.py`.

## Build tiny overlay using the already released image

This Dockerfile is intentionally separate from the frozen build. It inherits the parent image by digest, copies only changed runtime files, and checks the whole production overlay hash and real native CPU parser/CALC contract without model loading. No pip install, checkpoint download, or model repackage. Build must pass before publishing.

```bash
docker buildx build --platform linux/amd64 --load \
  -f deploy_final/Dockerfile.btc -t garnacho29s6/ai4industry:v226-final-btc6 .
```

The optional `Build BTC6 robust clipboard candidate` GitHub Actions workflow runs the same build with an opt-in push to a new tag only. It uses existing DockerHub secrets when push is enabled. It does not edit `latest`, original tag, original digest, or submitted compose. Do not submit candidate until the live GPU test passes and BTC permits updates.

Test on NVIDIA host with the existing four trial environment flags (other QA flags remain off as in parent/compose), port 9010. Example:

```bash
docker run --rm --gpus all --shm-size 2g -p 127.0.0.1:9010:8000 \
 -e AI4I_DEV34_MODE=trial -e AI4I_DEV40_MODE=trial \
 -e AI4I_DEV51_COMPAT=trial -e AI4I_DEV52_MODE=trial \
 garnacho29s6/ai4industry:v226-final-btc6
```

After READY, in another terminal: `python3 tests/btc_live_smoke.py --url http://127.0.0.1:9010`. On Colab/chroot use port 8000. Test both UI and API with actual BTC SC/MA/TF examples. If GPU tests pass, publish version tag and use registry-returned immutable digest in the BTC pull-only compose. Keep existing submission compose unchanged until then.

## Validation limits

Parser/ASGI test uses a synthetic native contract fixture; no actual FTReady runtime or model in source archive. Chromium uses mocked fetch because browser network navigation is restricted here. Full GPU accuracy, latency, actual Docker image build, L40S behavior and real inference on official MA/TF clipboard strings remains unverified. New grammar supports explicitly delimited multiline choices, not arbitrary all-inline choices or unlabeled answer boxes. Explicit exact-cardinality variants (e.g. choose exactly two) need a native bounds contract before support. No image input in new client; figure-dependent questions still use the existing AI Core retrieval, but missing actual external images cannot be reconstructed.

## BTC4 Astral UI-only changes
Full-viewport native dialog, rotating SVG sigil, bounded Canvas 2D sparks (68 mobile / 140 desktop; DPR cap 1.25), short non-blocking shockwave. Answer text is written synchronously when the response is decoded; no minimum loading duration or extra inference. Escape closes the effect without cancelling an in-flight request; paste replaces question after completion. Toggle effect off, reduced-motion preference respected, particles stop on close, success settle or hidden tab. Same parser/backend as BTC2. Chromium mock tests only; no real GPU or Docker validation. Standalone HTML preview is a separate artifact with simulated answers, not part of the production client.

BTC4: unified obsidian/brass editor and response, static star field and orbital lines, layered sigil, moving tapered energy arcs and bounded curved sparks. No parser or backend change relative to BTC3.

## BTC5 — official clipboard grammar
- Accept official `Câu hỏi (có nhiều đáp án đúng):` and `Câu hỏi (đúng hay sai?):` including standalone `1. MCQ` / `2. T/F` headings. MCQ is a category, not a single-choice override. Explicit type wins; unmarked defaults to SC.
- Metadata matching uses Unicode normalization, case folding, optional diacritic folding, flexible spaces, bracket variants, punctuation and compositional type grammar. The stem and answers are not semantically rewritten. Explicit T/F without an answer list receives the fixed binary options in the internal JSON; no predicted answer is inserted. Conflicting types, missing/truncated MCQ options, multiple questions, and unsupported exact cardinalities reject.
- UI displays binary results as ĐÚNG / SAI from canonical answer or verified label mapping, in both main and Astral views. No change to inference or animation timing.
- Exact teacher-supplied examples are parser test inputs only, no answer keys or question-specific rules in production. Native CPU gate and live smoke include all three official forms; actual Docker/native GPU validation still pending.

## Full-source deploy bundle
The root Compose and `deploy_final/compose.yml` now build BTC6 directly from `Dockerfile.btc`, with trial defaults and QA off. The GitHub Actions opt-in publish step also generates a pull-only compose from the actual push digest after anonymous manifest verification. See root README for the deployment path. Parent history is archived; the old Dockerfile remains only for provenance. No model/checkpoint or runtime behavior was modified during full-source packaging.

## BTC6 — token-based metadata classification
- Replaces the long alias list with compositional token recognition: both đúng/sai (or true/false) → TF; nhiều (or multiple/multi, all relevant choices) → MA; one/1/một/single → SC. Generic MCQ is neutral. The classifier operates on bounded leading metadata, not the question body.
- NFKC, casefold, diacritic folding, whitespace, punctuation and common Markdown wrappers for metadata. Original question/options remain NFC and are not semantically rewritten. Full-width and Markdown option labels are accepted; option contents remain unchanged.
- Explicit conflicting/unknown type labels and unsupported numeric cardinalities (e.g. exactly 2) reject rather than silently using SC or relaxing constraints. At least 2 is consistent with the existing MA range. Bare leading technical brackets are not treated as metadata without a type cue. Legacy exact grammar and inline quick-mode are unchanged.
- `python3 tests/test_btc6_formats.py` covers 6,720 generated combinations plus content preservation, malformed and conflicting inputs. It runs in the build workflow before pulling the parent. Native CPU gate adds one novel metadata variant per type. No model, solver, UI animation, service or extra inference changes. GPU validation pending.
- References: https://unicode.org/faq/normalization.html ; https://docs.python.org/3/library/re.html
