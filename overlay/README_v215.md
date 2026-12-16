# AI4Industry v2.10.5 — Core Competition RC

**Release candidate, chưa phải bản thi đấu đã được kiểm định.** Giữ Qwen3.5-4B + FT3 Epoch 2, NF4-FP16, E5, TII guard, RAG, fixed512, toàn bộ Knowledge/Formula Review v2.10.4. Không train lại, không thay model, không thêm OCR trong RC này. Mỗi process chỉ install đúng một profile. Không tự đảo TF từ free-text reasoning.

## 1. Colab
Upload `AI4Industry_v215_Core_Competition_Source.zip` vào `MyDrive/AI4Industry/uploads/`. Giữ runtime FTReady, adapter FT3, benchmark runner, experiment pack cũ. Mở `AI4Industry_v215_Core_Competition.ipynb`, Run All. Mặc định `v215_balanced`, chỉ Epoch 2. Đổi RUN_NAME khi đổi cấu hình. Notebook dùng hash kiểm tra source/runtime/adapter, reuse workspace/cache, không load lại GPU weights giữa từng câu. GPU benchmark chưa chạy ở môi trường bàn giao này.

| Profile | Công dụng |
|---|---|
| `v215_accuracy` | v214_review_knowledge đã đo 169/170; thêm telemetry, không sửa đáp án |
| `v215_balanced` | Full KB + v213 speed; Short Reasoning chỉ SC, TF khó giữ prompt gốc |
| `v215_speed` | Full KB + v213 speed nguyên bản (23 direct, 58 short theo CPU audit) |
| `v215_race` | Direct Answer toàn bộ R1 SC không vision, TF giữ router thận trọng |
| `v215_tail` | Thử Short Reasoning cho R1 SC có vision; full budget, ảnh/RAG giữ nguyên |
| `v215_profile` | Balanced + streamer timing TTFT/decode; dùng đo chẩn đoán riêng, không so latency trực tiếp với production |

`v215_balanced` là ứng viên kiểm định đầu tiên, **không mặc định được chấp nhận**. Race và tail là ablation, không bật chung. Mức go/no-go đề xuất: ≥167/170 (98,24%) development, zero invalid/timeout, so sánh regression với v214_accuracy; xem HardBench100 và bộ kiểm định độc lập trước khi freeze. Mục tiêu L40S mean/P50 2–3s P95<7s chưa đo. Nếu candidate không đạt, fallback `v215_accuracy` sau smoke; bản v214 cũ nguyên vẹn.

## 2. Parameter audit
Count dense safetensors header shapes of generator including vision, E5 and LoRA BEFORE NF4 packing. Check shard coverage, reject packed weights. TII is a learned component, identify exact weight artifact from measured FTReady hash; for JSON reserve conservatively (not a precise count of learned coefficients), for supported numeric array formats count elements. Budget tokenizer has no neural weights. JSON contains total and remaining versus 7,000,000,000. Actual checkpoint files are not available here; report is generated on user's Drive/runtime, not invented. Missing/unknown TII or checkpoint budget fails competition startup. This checkpoint audit is conservative for stored tensors, not proof of arbitrary missing/generated parameters or organizer acceptance. OCR is not in the budget yet; audit again after integrating it.

## 3. Competition runtime
Run with existing verified model snapshots + indexes + matching FTReady and pinned Epoch 2 adapter:

```bash
AI4I_PYTHON=/path/to/venv/bin/python bash start_v215.sh /path/to/AI4Industry_v2_6_2_CompetitionReady /path/to/epoch_2 v215_accuracy
```

After GPU selection, pass winning profile explicitly. Startup checks hash, Quick exact options/type, parameter budget, loads engine exactly once and runs four warm-up prompts before READY. Same resource identities must remain across requests. No question history appended, no model reload. KB text/structured tables and vector indexes are already held in memory. Retrieved image files may still be read per request; this is intentionally not a full image cache. `--smoke-only` performs readiness checks and exits; outputs readiness memory RSS/VRAM in logs. Input one line Quick Mode `ma ...? a, ...; b, ...; c, ...; d, ...`, no extra instructions. `/status`, `/exit`. TF human outputs Đ/S, MA letters, no reasoning shown. Timing starts after prompt submission, excludes typing/capture/hand raising. Session debug logged separately.

Optional `release_v215.py --runtime ... --adapter ... --out ... --with-weights` stages exact runtime, inference-only overlay, adapter, existing verified models/indexes. No benchmark ZIP or gold files in stage. Without `--with-weights`, user must provide weights/indexes. Requires compatible installed Python/CUDA dependencies; not a standalone container image. The stage itself must be run on actual prepared FTReady (unavailable in this CPU handoff). No downloading on contest server.

## 4. Test / limitations
Local tests run against older handoff runtime, not actual FTReady. Two previous Quick tests skip (legacy parser). Actual notebook verifies real runtime, including Quick regression and TII. CPU audit is development only: 17/17 deterministic predictions correct; routing hints are not GPU accuracy. No independent final benchmark was opened/created; supply a verified runner and SHA after locking one variant. Do not tune on final results. No OCR or new camera/UI. Separate OCR branch can be integrated after core lock.
