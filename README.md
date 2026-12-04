# Invoice extractor

Takes a supplier invoice as a text-layer PDF and gives back structured JSON,
then decides whether it can be posted automatically or needs a human to look
at it.

The extraction isn't really the interesting part. The fork at the end is.
Nothing decides between posting and review except arithmetic and a threshold,
and both are things a finance team can check themselves.

## Running it

```
python make_samples.py
python extract.py
python extract.py path/to/invoice.pdf
```

## How it works

Fields come out into a fixed schema. Anything it can't find stays null rather
than becoming an empty string, so a failed extraction doesn't quietly look
like a successful one.

Then six checks, all plain code with no model involved: every field present,
line items summing to the subtotal, subtotal plus tax matching the total,
quantity times unit price per line, the vendor existing on the vendor master,
and the TRN being fifteen digits.

Confidence starts at 1.0 and drops 0.15 for each failed check. Above the
threshold with nothing failing, it posts. Otherwise it goes to review carrying
the reason in plain English, so the reviewer knows which field to look at
instead of rechecking the whole document.

`CONFIDENCE_THRESHOLD` is the dial. Raise it and more gets reviewed, fewer
errors escape. In a real deployment the client sets it, starting conservative
and widening once there's data to justify it.

```
invoice_001.pdf  POST_TO_ERP   confidence 1.00
invoice_002.pdf  POST_TO_ERP   confidence 1.00
invoice_003.pdf  HUMAN_REVIEW  confidence 0.85
  FAILED  line items sum to 1875.00 but subtotal says 1975.00
```

The third sample is broken on purpose, otherwise there's nothing to see.

## What it doesn't do

Quite a lot, and the gaps are most of the real work.

No OCR, so scans are out of scope, and in practice that's where extraction
accuracy is won or lost. Extraction is regex against known layouts, and since
I generated the sample invoices myself they work by construction; real supplier
layouts would break them quickly. Production would use Azure Document
Intelligence's prebuilt invoice model with an LLM pass for whatever it misses.

There's no three-way match either, because that needs an ERP to talk to, and
it's the check that catches most real errors. No duplicate detection, no
idempotent posting, no audit trail. The confidence score just counts failures
rather than combining with per-field confidences from a model.

Tested on three invoices, none of them real.

## Next

OCR, then a proper extraction model, then the three-way match. In that order,
because that's the order they affect accuracy.
