# AI4Industry v218 — Input Studio v6 / text-only transport

Core v215_balanced overlay preserved byte-for-byte. Existing FTReady parser (`predict_raw_with_trace`) receives raw text unchanged. Browser OCR is integrated in the web UI (Input Studio v6); only text is sent to Core. No server OCR, screenshot upload, review ticket, external image adapter or screenshot pixel matcher. Internal FTReady visual routing/retrieval is unchanged, not independently validated in this archive. `/api/text` accepts only `{"raw":"..."}`. Answer metadata includes `image_assets` and `visual_tokens`.

For a question referring to a figure, preserve original reference and labels in text; add an exact figure number only if known. Generic "hình sau" may be insufficient for retrieval; do not invent a number. This release does not implement an asset picker or external image fallback. If retrieval fails, manually transcribe relevant labels/relationships if permitted. Use only within contest rules.

## Run / stage
Requires existing verified FTReady runtime and FT3 E2 adapter, not included. First prepare static browser OCR assets (Internet needed once): `bash image_app/web/prepare_offline.sh`. For text-only operation, this step is optional when running directly; Docker staging checks assets. From source root, with the existing environment:

```bash
export PYTHONPATH=/path/to/FTReady:$PWD/overlay:$PWD/image_app
export AI4I_ADAPTER=/path/to/epoch_2
python -m uvicorn service:app --host 0.0.0.0 --port 8000 --workers 1
```

Stage offline Docker context (new output directory):

```bash
PYTHONPATH="$PWD/overlay:$PWD/image_app" python image_app/stage_image.py --runtime /path/to/FTReady --adapter /path/to/epoch_2 --out /path/to/new-context
```

Open http://localhost:8000/ (or the deployed Core URL) for the integrated input. See `image_app/web/README.md` for shortcuts.

Old notebooks referencing OCR paths, `--ocr`, or `/api/image` must be adapted; not included. Drive convention: source upload under AI4Industry/uploads; logs and results under AI4Industry/experiments.

Audit covers server only (generator/vision, encoder, adapter, TII). Client Tesseract may count under the competition rules; include separately as required. No weights shipped here. Tests use fake engine, not GPU inference. `PYTHONPATH=image_app python -m unittest discover -s image_app -p test_text.py` from source root. No claims of end-to-end accuracy or real image retrieval success.
