from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

WIDTH, HEIGHT = A4


def row(description, qty, unit, amount):
    return "{}{}{}{}".format(
        description.ljust(34),
        str(qty).rjust(5),
        "{:.2f}".format(unit).rjust(12),
        "{:.2f}".format(amount).rjust(12),
    )


def build(path, header, meta, items, subtotal, tax_rate, tax, total):
    c = canvas.Canvas(path, pagesize=A4)
    y = HEIGHT - 60

    c.setFont("Courier-Bold", 13)
    for line in header:
        c.drawString(50, y, line)
        y -= 16

    y -= 10
    c.setFont("Courier", 10)
    for line in meta:
        c.drawString(50, y, line)
        y -= 14

    y -= 14
    c.setFont("Courier-Bold", 10)
    c.drawString(50, y, "DESCRIPTION".ljust(34) + "QTY".rjust(5)
                 + "UNIT".rjust(12) + "AMOUNT".rjust(12))
    y -= 14

    c.setFont("Courier", 10)
    for desc, qty, unit, amount in items:
        c.drawString(50, y, row(desc, qty, unit, amount))
        y -= 14

    y -= 16
    c.setFont("Courier", 10)
    c.drawString(50, y, "Subtotal:".ljust(44) + "{:.2f}".format(subtotal).rjust(12))
    y -= 14
    c.drawString(50, y, "VAT {}%:".format(tax_rate).ljust(44) + "{:.2f}".format(tax).rjust(12))
    y -= 14
    c.setFont("Courier-Bold", 10)
    c.drawString(50, y, "Total:".ljust(44) + "{:.2f}".format(total).rjust(12))

    c.save()
    print("wrote", path)


build(
    "samples/invoice_001.pdf",
    ["GULF SUPPLIES TRADING LLC", "Dubai, United Arab Emirates"],
    [
        "TRN: 100234567800003",
        "Invoice Number: INV-2026-0417",
        "Invoice Date: 2026-11-18",
        "Due Date: 2026-12-18",
        "Currency: AED",
        "Purchase Order: PO-55021",
    ],
    [
        ("Steel brackets 40mm", 120, 12.50, 1500.00),
        ("Hex bolts M8 box of 100", 8, 45.00, 360.00),
        ("Delivery charge", 1, 150.00, 150.00),
    ],
    subtotal=2010.00, tax_rate=5, tax=100.50, total=2110.50,
)

build(
    "samples/invoice_002.pdf",
    ["NORTHWIND LOGISTICS FZE", "Jebel Ali Free Zone, UAE"],
    [
        "TRN: 100988776600003",
        "Invoice Number: NW-8842",
        "Invoice Date: 2026-11-22",
        "Due Date: 2026-12-22",
        "Currency: USD",
        "Purchase Order: PO-55044",
    ],
    [
        ("Freight forwarding Jebel Ali", 1, 2400.00, 2400.00),
        ("Customs handling", 3, 180.00, 540.00),
    ],
    subtotal=2940.00, tax_rate=5, tax=147.00, total=3087.00,
)

build(
    "samples/invoice_003.pdf",
    ["ALPHA OFFICE SUPPLIES LLC", "Abu Dhabi, United Arab Emirates"],
    [
        "TRN: 100445566770003",
        "Invoice Number: AOS-1193",
        "Invoice Date: 2026-11-25",
        "Due Date: 2026-12-25",
        "Currency: AED",
        "Purchase Order: PO-55077",
    ],
    [
        ("A4 paper 80gsm per ream", 150, 9.50, 1425.00),
        ("Toner cartridge black", 5, 90.00, 450.00),
    ],
    subtotal=1975.00, tax_rate=5, tax=98.75, total=2073.75,
)
