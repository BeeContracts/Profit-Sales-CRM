# Profit Per Sale CRM

A desktop Python app for tracking product or part sales, calculating markup, tax, total revenue, and gross profit, while also generating invoices, receipts, and Stripe-ready payment link payloads.

## Features

- add/edit/delete product or part sales
- calculate subtotal, tax, total, and gross profit
- status tracking for draft, pending payment, paid, or cancelled sales
- generate invoice text
- generate receipt text
- generate Stripe payment-link payload templates
- export records to JSON and CSV
- local autosave to JSON
- clean recruiter-friendly desktop GUI

## Security / GitHub Safety

This repo is designed to be safe for GitHub:

- no real Stripe keys
- no real customer email addresses
- no real API secrets
- placeholder values only for public code examples
- real payment config should live in local ignored files or environment variables

Example safe placeholders:

```json
{
  "publishable_key": "pk_live_XXXXXXXXXXXXXXXXXXXXXXXX",
  "secret_key": "sk_live_XXXXXXXXXXXXXXXXXXXXXXXX",
  "price_id": "price_XXXXXXXXXXXXXXXXXXXXXXXX",
  "customer_email": "__CUSTOMER_EMAIL__"
}
```

## Project Structure

```bash
profit-sales-crm/
├── profit_sales_crm.py
├── sample_sales.json
├── stripe_config.example.json
├── run_crm.bat
├── launch_crm.sh
├── app_icon.svg
├── app_icon.png
├── app_icon.ico
├── build_exe_instructions.md
├── .gitignore
├── requirements.txt
└── README.md
```

## How to Run

### Windows
Double-click:

```bash
run_crm.bat
```

### Linux / macOS
```bash
python3 profit_sales_crm.py
```

## License

MIT
