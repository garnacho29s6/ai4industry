# syntax=docker/dockerfile:1
FROM garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0 AS prepare
WORKDIR /tmp/final-source
COPY overlay/ overlay/
COPY image_app/ image_app/
COPY tests/materialize_reviewed_evidence.py tests/materialize_reviewed_evidence.py
COPY tests/fullbook_original_manifest.json tests/fullbook_original_manifest.json
COPY tests/reviewed_evidence_*.zip tests/
COPY deploy_final/install_overlay.py install_overlay.py
RUN python tests/materialize_reviewed_evidence.py && python install_overlay.py /tmp/final-source /app
FROM garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0
WORKDIR /app/runtime
COPY --from=prepare /app/overlay/ /app/overlay/
COPY --from=prepare /app/image_app/ /app/image_app/
COPY deploy_v226/check_dependencies.py deploy_v226/snapshot_constraints.py /tmp/final-deps/
RUN python /tmp/final-deps/check_dependencies.py snapshot /tmp/final-deps/before.json && python /tmp/final-deps/snapshot_constraints.py /tmp/final-deps/before.json /tmp/final-deps/constraints.txt && python -m pip install --no-cache-dir -c /tmp/final-deps/constraints.txt pint==0.25.3 z3-solver==4.16.0.0 rapidfuzz==3.14.7 flexcache==0.3 flexparser==0.4 platformdirs==4.15.1 && python /tmp/final-deps/check_dependencies.py verify /tmp/final-deps/before.json && python -m pip check
ENV PYTHONPATH=/app/runtime:/app/overlay:/app/image_app HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_THREAD_LIMIT=2 PYTHONUNBUFFERED=1 AI4I_ADAPTER=/app/epoch_2 \
 AI4I_FULLBOOK_MODE=shadow AI4I_V226_MODE=guard AI4I_V226_PLANNER=off AI4I_V226_COMPACT=off AI4I_V226_PLAN_FAST=guard AI4I_V226_NLI=off AI4I_V226_EXPERTS=off AI4I_V226_TEXT_MODE=assist AI4I_V226_TEXT_RANK=contrastive AI4I_V226_TEXT_PROOF=guard AI4I_V226_CHOICE=off AI4I_V226_CLAIM_MODE=guard AI4I_V226_SEMANTIC_CLAIM=guard AI4I_V228_SHADOW=off AI4I_V228_READER=off \
 AI4I_DEV30_SHADOW=on AI4I_DEV31_R2P=on AI4I_DEV32_PROP=on AI4I_DEV34_MODE=shadow AI4I_DEV40_MODE=shadow AI4I_DEV51_COMPAT=shadow AI4I_DEV52_MODE=shadow AI4I_DEV30_QA=off AI4I_DEV34_QA=off AI4I_DEV40_QA=off AI4I_DEV40_GC_QA=off AI4I_DEV51_QA=off
RUN --network=none python /app/runtime/verify_assets.py && python -c 'from release_v215 import check_runtime,check_overlay; from dev30_service import verify_shadow; from dev40_service import verify_visual; from ai4industry.runtime import ROOT; check_runtime(ROOT,"/app/epoch_2");check_overlay();verify_shadow();verify_visual()'
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=300s --retries=5 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3).read()"
CMD ["python","-m","uvicorn","dev51_service:app","--host","0.0.0.0","--port","8000","--workers","1","--no-access-log"]
