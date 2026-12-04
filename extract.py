import json
import os
import re
import sys

import pdfplumber

CONFIDENCE_THRESHOLD = 0.90

FIELD_PATTERNS = {
    "invoice_number": r"Invoice Number:\s*(\S+)",
    "invoice_date": r"Invoice Date:\s*(\d{4}-\d{2}-\d{2})",
    "due_date": r"Due Date:\s*(\d{4}-\d{2}-\d{2})",
    "currency": r"Currency:\s*([A-Z]{3})",
    "tax_registration_number": r"TRN:\s*(\d+)",
    "purchase_order": r"Purchase Order:\s*(\S+)",
    "subtotal": r"Subtotal:\s*([\d,]+\.\d{2})",
    "tax": r"VAT\s*\d+%:\s*([\d,]+\.\d{2})",
    "total": r"Total:\s*([\d,]+\.\d{2})",
}

MONEY_FIELDS = {"subtotal", "tax", "total"}

LINE_ITEM = re.compile(
    r"^(?P<description>.+?)\s+(?P<quantity>\d+)\s+"
    r"(?P<unit_price>[\d,]+\.\d{2})\s+(?P<amount>[\d,]+\.\d{2})$"
)

VENDOR_MASTER = {
    "GULF SUPPLIES TRADING LLC",
    "NORTHWIND LOGISTICS FZE",
    "ALPHA OFFICE SUPPLIES LLC",
}


def money(text):
    return round(float(text.replace(",", "")), 2)


def read_text(path):
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def extract(text):
    doc = {"vendor_name": None, "line_items": []}

    for line in text.splitlines():
        if line.strip():
            doc["vendor_name"] = line.strip()
            break

    for field, pattern in FIELD_PATTERNS.items():
        match = re.search(pattern, text)
        if match is None:
            doc[field] = None
        elif field in MONEY_FIELDS:
            doc[field] = money(match.group(1))
        else:
            doc[field] = match.group(1)

    for line in text.splitlines():
        match = LINE_ITEM.match(line.strip())
        if match is None:
            continue
        doc["line_items"].append({
            "description": match.group("description").strip(),
            "quantity": int(match.group("quantity")),
            "unit_price": money(match.group("unit_price")),
            "amount": money(match.group("amount")),
        })

    return doc


def validate(doc):
    failures = []

    for field in list(FIELD_PATTERNS) + ["vendor_name"]:
        if doc.get(field) is None:
            failures.append("missing field: {}".format(field))

    if not doc["line_items"]:
        failures.append("no line items found")

    if doc["line_items"] and doc.get("subtotal") is not None:
        line_total = round(sum(item["amount"] for item in doc["line_items"]), 2)
        if abs(line_total - doc["subtotal"]) > 0.01:
            failures.append(
                "line items sum to {:.2f} but subtotal says {:.2f}".format(
                    line_total, doc["subtotal"])
            )

    if doc.get("subtotal") is not None and doc.get("tax") is not None \
            and doc.get("total") is not None:
        expected = round(doc["subtotal"] + doc["tax"], 2)
        if abs(expected - doc["total"]) > 0.01:
            failures.append(
                "subtotal plus tax is {:.2f} but total says {:.2f}".format(
                    expected, doc["total"])
            )

    for index, item in enumerate(doc["line_items"], start=1):
        expected = round(item["quantity"] * item["unit_price"], 2)
        if abs(expected - item["amount"]) > 0.01:
            failures.append(
                "line {}: {} x {:.2f} is {:.2f} but amount says {:.2f}".format(
                    index, item["quantity"], item["unit_price"],
                    expected, item["amount"])
            )

    if doc.get("vendor_name") and doc["vendor_name"] not in VENDOR_MASTER:
        failures.append("vendor not on the vendor master: {}".format(
            doc["vendor_name"]))

    trn = doc.get("tax_registration_number")
    if trn is not None and len(trn) != 15:
        failures.append("tax registration number is {} digits, expected 15".format(
            len(trn)))

    return failures


def confidence(doc, failures):
    return round(max(0.0, 1.0 - 0.15 * len(failures)), 2)


def process(path):
    doc = extract(read_text(path))
    failures = validate(doc)
    score = confidence(doc, failures)

    doc["_source_file"] = os.path.basename(path)
    doc["_validation_failures"] = failures
    doc["_confidence"] = score
    doc["_decision"] = "post_to_erp" if (
        not failures and score >= CONFIDENCE_THRESHOLD) else "human_review"
    return doc


def main(paths):
    posted, review = [], []

    for path in paths:
        doc = process(path)
        out_path = os.path.join("out", doc["_source_file"].replace(".pdf", ".json"))
        with open(out_path, "w") as handle:
            json.dump(doc, handle, indent=2)

        (posted if doc["_decision"] == "post_to_erp" else review).append(doc)

        print("\n{}  {}  confidence {:.2f}".format(
            doc["_source_file"], doc["_decision"].upper(), doc["_confidence"]))
        print("  vendor   {}".format(doc["vendor_name"]))
        print("  number   {}".format(doc["invoice_number"]))
        print("  total    {} {}".format(doc["currency"], doc["total"]))
        for failure in doc["_validation_failures"]:
            print("  FAILED   {}".format(failure))

    total = len(posted) + len(review)
    rate = (100.0 * len(posted) / total) if total else 0.0
    print("\n" + "-" * 60)
    print("{} invoices: {} posted automatically, {} to human review".format(
        total, len(posted), len(review)))
    print("straight-through rate: {:.0f}%".format(rate))
    print("JSON written to out/")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        args = sorted(
            os.path.join("samples", name)
            for name in os.listdir("samples") if name.endswith(".pdf")
        )
    main(args)
