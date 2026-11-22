# NixSec Document AI Evaluation — Starter Prototype

This is a **working technical prototype**, not a commercially validated benchmark.

It generates 30 entirely fictional Australian tax invoices (or any number specified), a matching JSONL answer key, realistic but controlled image degradation and an evaluation script that grades model-extracted fields. It also includes a basic optional Tesseract OCR baseline.

## What's inside

- `generate.py`: deterministic source records -> PDFs -> rasterised scanned invoice images, labelled by challenge scenario.
- `score.py`: field-level accuracy, fully correct document accuracy, scenario-level breakdown and failure detail.
- `baseline_tesseract.py`: optional basic OCR+regex extraction. A real OCR baseline, **not** a commercial AI extraction system.
- `test_benchmark.py`: scoring validation unit tests.
- `audit.py`: automated verification of generated totals, line items and visible PDF text.
- `.github/workflows/build-benchmark.yml`: builds, audits, runs an actual OCR baseline and exports results in GitHub Actions.
- `demo_dataset/`: 30 generated PDFs, 30 corresponding scanned PNGs, `ground_truth.jsonl` and a manifest.
- `results.json`: metrics from the included Tesseract sample run, if present.

## How to run

Requires Python 3.10+, and (for the optional baseline) the Tesseract executable.

```bash
python -m pip install -r requirements.txt
python generate.py --count 30
python audit.py --dataset demo_dataset
python -m unittest test_benchmark.py
```

To try basic OCR on 10 documents (install `tesseract-ocr` separately if needed):

```bash
python baseline_tesseract.py --dataset demo_dataset --limit 10 --out baseline_predictions.jsonl
python score.py --truth demo_dataset/ground_truth.jsonl --predictions baseline_predictions.jsonl --out results.json
```

Important: `--limit 10` checks only ten images. Because `score.py` scores the **entire** truth file and treats absent predictions as failed, run without `--limit` for valid full-dataset scores. For a small rapid test, create a matching 10-line truth file first or review document-specific failures. Any `results.json` in this package states its sample coverage.

## Prediction format

Every prediction must be one JSON object per line in a `.jsonl` file. Example:

```json
{"document_id":"INV-0001","supplier":"Ironwood Office Supplies","invoice_number":"NX-202601","issue_date":"2026-01-01","due_date":"2026-01-02","currency":"AUD","subtotal_cents":10000,"gst_cents":1000,"printed_total_cents":11000,"arithmetic_mismatch":false}
```

Amounts are **integer cents**; dates are ISO `YYYY-MM-DD`; absent/unreadable fields should be `null`. Model predictions must never be populated from the answer key.

## Critical benchmark rules

1. Test using `scan_images/*.png`, **not** the native text PDFs in `pdf_source` (those allow direct digital text extraction).
2. Correct `printed_total_cents` means the **actual text printed on the invoice**, even if it is arithmetically wrong. `arithmetic_mismatch` measures recognition of a financial inconsistency.
3. This starter set uses 3 layouts and 8 known challenge scenarios; low variety is intentional for prototyping. It **does not establish real-world performance**.
4. Before selling: add broader layout families, hold out unseen templates, establish precise split policy, independently review samples and all anomalous truth labels, check near-duplicates, add receipts and multi-page documents if buyers ask, and benchmark against multiple serious extraction models.
5. Results must disclose the model, model version, prompts, retry rules, image resolution, sample counts, scoring normalisation and failures. Never make accuracy claims based on the generator validating its own truth.
6. All content is fictional and is not intended for use as a legal, financial or tax document.

## Running on Android Termux

You can host the code on GitHub and execute generation in GitHub Actions, or run it on a computer with Python and Tesseract. Some binary Python libraries may not install easily in Termux. A GitHub Actions workflow or a hosted development environment avoids that problem.

## Using GitHub Actions (without running Python locally)

In the NixSec repository, the workflow is installed at `.github/workflows/nixsec-ocr-benchmark.yml`. When the full source tree is available, open **Actions** > **Build and test OCR benchmark** > **Run workflow**. When the run finishes, the *nixsec-ocr-prototype* artifact contains newly generated documents and OCR baseline results. The workflow installs the required dependencies on the hosted GitHub runner.

## Prototype baseline result (30 invoices)

The included `results.json` is from a real run of Tesseract OCR plus rule-based field extraction: **96.7% field accuracy; 90.0% fully correct documents**. This dataset is much too simple to demonstrate commercial benchmark value, and the baseline does not prove performance on unseen real-world invoices. It is a plumbing/integration test only.


## Repository layout

This project is maintained in `datasets/ocr-benchmark-starter/` of the NixSec repository. Source code, labels and baseline results are versioned. PDF and PNG benchmark outputs are **generated during GitHub Actions** and included in its downloadable build artifact; they are not committed to the repository to avoid needless generated binaries in version control.
