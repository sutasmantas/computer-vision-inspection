# Gauge

**Verification:** [claim-to-artifact map and rerun commands](https://sutasmantas.github.io/evidence/#gauge) · [machine-readable receipt](https://sutasmantas.github.io/evidence/receipt.json)

Gauge is a local industrial visual-inspection station. It takes a public
metal-part image through an adopted OpenCV preprocessing and feature pipeline,
scores it with a pinned CPU SVM, localizes candidate defect regions, and returns
one of three operational outcomes:

- `PASS` — the signal is below the conservative auto-pass boundary;
- `HOLD` — uncertainty is persisted for a human disposition;
- `REJECT` — the signal is above the conservative auto-reject boundary.

![Gauge inspection station](docs/screenshots/gauge-station-1440.png)

[Open the live inspection station](https://sutasmantas.github.io/computer-vision-inspection/)

## What is real

- OpenCV foreground focus, CLAHE normalization, threshold/morphology stages,
  contour/shape features, grayscale statistics, color statistics, and HOG;
- an RBF SVM trained from 288 bundled metal-nut images;
- PASS and REJECT boundaries selected from five-fold out-of-fold training
  probabilities; the held-out split does not select those thresholds;
- local residual/color candidate regions with original, overlay, heat, and mask
  outputs;
- a deterministic source and overlay SHA-256 for reproducible fixture proof;
- a durable JSON review pocket with idempotent human PASS/REJECT writes;
- a bounded JSON inference API with fixture and base64 image inputs;
- explicit invalid-input, unavailable-model, injected-failure, and retry states.

On the fixed 47-image held-out fixture split, the conservative policy
auto-dispositions 29.8% of images with 100% observed auto-action accuracy and
routes 70.2% to review.

## Quickstart

Python 3.11 or newer is required.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m gauge.api --port 8765
```

Open `http://127.0.0.1:8765`. The first working state runs the pinned local
model against a public color-defect fixture; no API key or hosted provider is
used.

Run the complete API workflow smoke test in another terminal:

```powershell
python scripts\smoke.py
```

Rebuild the model, policy, reference calibration, held-out evaluation, and
error analysis from the bundled train/test images:

```powershell
python -m gauge.training
```

The rebuild is deterministic with the pinned dependency set and random state.

## API

Inspect a bundled public fixture:

```powershell
$body = @{ fixture_id = "defective-scratch_018" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/api/inspect `
  -ContentType application/json -Body $body
```

Inspect an uploaded PNG/JPEG by sending `image_base64` instead of `fixture_id`.
Decoded images are limited to 4 MiB and the JSON body to 6 MiB. Arbitrary server
paths are not accepted.

Resolve a `HOLD` item:

```json
POST /api/reviews
{
  "inspection_id": "<id from /api/inspect>",
  "disposition": "PASS",
  "note": "Operator checked the candidate region",
  "idempotency_key": "line-qa-04-part-001-pass"
}
```

Useful reads are `GET /api/health`, `GET /api/state`, `GET /api/evaluation`, and
`GET /api/reviews`.

## Verification

```powershell
python -m ruff check gauge tests scripts
python -m unittest discover -s tests -v
python scripts\smoke.py
node --check web\app.js
```

Optional rendered verification:

```powershell
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python scripts\browser_verify.py
```

The browser verifier exercises image modes, model-failure/retry, HOLD review
resolution, console errors, horizontal overflow, and screenshots at 1440,
1024, and 390 CSS pixels.
