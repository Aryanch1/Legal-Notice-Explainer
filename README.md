# Legal Notice Explainer

Legal documents are written in a language most people cannot read. A demand
notice, a rental agreement, a termination clause: the important parts (the
deadline, the amount, what happens if you do nothing) hide inside hard words
like *hereinafter*, *indemnify*, and *failing which*.

This tool explains them in plain words. Paste any legal notice, agreement
clause, or official letter, and it tells you:

- **What this is** — a demand notice, a rental agreement, a summons, and so on
- **What they are saying** — the document's sentences with the hard words
  explained in brackets, right where they appear
- **Dates and deadlines** — every date, including hidden ones like
  "within 15 days of receipt"
- **Money involved** — every amount, in Rs, INR, ₹, $, rupees, or dollars
- **Things you must do or face** — the obligation sentences (shall, must,
  required to, failing which), pulled out on their own
- **Words explained** — a 48-word plain-language glossary of legal terms
- **If you ignore this** — the realistic consequence of doing nothing
- **Suggested next steps** — a short, sensible checklist

It runs fully offline. No document ever leaves your machine.

> **Important:** this tool explains documents in plain words only. It is
> **not legal advice**. If the matter is serious, involves a court, a large
> amount of money, or a deadline you might miss, consult a qualified lawyer.

## Who it helps

- Anyone who receives a legal or demand notice and cannot tell what it wants
- Tenants and landlords reading a rental agreement before signing
- Employees reading an offer letter, a non-compete, or a severance clause
- Small business owners reading contracts, loan notices, and recovery letters
- Students and families who cannot afford a lawyer for a first reading

## Install

Python 3.10 or newer. The command line tool uses only the standard library.
The web API needs Flask:

```bash
pip install -r requirements.txt
```

## How to use

### Command line

```bash
python explain_legal.py samples/cheque_bounce_notice.txt
```

Or paste text directly (end with Ctrl-D):

```bash
python explain_legal.py
```

### Web API

```bash
python app.py
curl -X POST http://127.0.0.1:5000/explain \
  -H "Content-Type: application/json" \
  -d '{"text": "You shall pay Rs. 5,00,000 within 15 days of receipt of this notice."}'
```

Returns the same explanation as JSON. `GET /health` returns `{"status": "ok"}`.
An empty text returns HTTP 400 with an error message.

## Real example

Input: `samples/cheque_bounce_notice.txt`, a cheque bounce demand notice.
Actual output of the tool (trimmed):

```
================================================================
WHAT THIS IS
================================================================
This looks like a: legal notice / demand notice
Laws it refers to: Section 138 of the Negotiable Instruments Act, 1881

----------------------------------------------------------------
WHAT THEY ARE SAYING (in plain words)
----------------------------------------------------------------
  - You issued cheque number 482910 dated 28 February 2026 for Rs. 5,00,000 towards payment of goods supplied to you.
  - You are a defendant [the person or company against whom a case is filed in court] in the eyes of the law if this matter proceeds.
  - You shall pay the sum of Rs. 5,00,000 together with interest within 15 days of receipt of this notice.
  - You must also pay Rs. 11,000 towards the cost of this notice.

----------------------------------------------------------------
DATES AND DEADLINES
----------------------------------------------------------------
  - 12 March 2026
  - 28 February 2026
  - 3 March 2026
  - within 15 days of receipt

----------------------------------------------------------------
MONEY INVOLVED
----------------------------------------------------------------
  - Rs. 5,00,000
  - Rs. 11,000

----------------------------------------------------------------
THINGS YOU MUST DO OR FACE (obligation sentences)
----------------------------------------------------------------
  - You shall pay the sum of Rs. 5,00,000 together with interest within 15 days of receipt of this notice.
  - Failing which, my client shall be constrained to initiate legal proceedings against you, and you shall be liable for all costs and consequences thereof.
  - You must also pay Rs. 11,000 towards the cost of this notice.
```

Second sample, `samples/rental_agreement.txt`, extracts the two parties
(Mr. Anil Deshpande and Ms. Sara Khan), the rent (Rs. 18,000) and deposit
(Rs. 54,000), the 30 days' notice period, and explains *hereinafter*,
*lock-in*, *arbitration*, *jurisdiction*, *consent*, and *indemnify*.

## How it works

1. **Read and split.** The text is cleaned and split into sentences.
   Abbreviations like "Rs." and "Mr." are protected first, so amounts are
   never cut in half.
2. **Classify.** Keyword patterns decide what kind of document it is:
   demand notice, summons, rental agreement, employment document, loan
   recovery notice, consumer complaint, or a general contract.
3. **Extract.** Pattern matching pulls out dates in many formats
   (12 March 2026, March 12 2026, 12/03/2026, 2026-03-12), relative
   deadlines ("within 15 days of receipt", "30 days' notice"), money
   amounts (Rs, INR, ₹, $, rupees, dollars, including lakh and crore
   wording), section and act references (Section 138 of the Negotiable
   Instruments Act, 1881), and the parties ("between X and Y").
4. **Explain the words.** Every glossary term found in the text is listed
   with its plain meaning, and inside the "What they are saying" section
   each hard word is followed by its plain meaning in brackets.
5. **Flag obligations.** Sentences containing shall, must, required to,
   failing which, or liable to pay are collected as "things you must do
   or face".
6. **Assemble.** The sections are combined with a consequence paragraph
   matched to the document type, a next-steps checklist built from what
   was actually found, and the not-legal-advice note, which appears in
   every output.

## Tests

```bash
python -m unittest discover -s tests -v
```

21 tests cover the glossary (48 terms), extraction from both samples
(deadline, money claim, section reference, parties, notice period),
obligation flagging, empty and edge-case input, and the Flask API.

## Project structure

```
legal-explainer/
├── explain_legal.py          core logic + command line tool
├── app.py                    Flask web API (POST /explain, GET /health)
├── glossary.json             48 legal terms in plain words
├── requirements.txt          flask (only needed for the API)
├── samples/
│   ├── cheque_bounce_notice.txt
│   └── rental_agreement.txt
├── tests/
│   └── test_explain.py       21 tests
├── LICENSE                   MIT
└── README.md
```

## License

MIT. Copyright (c) 2026 Aryanmouli Cherupalli.
