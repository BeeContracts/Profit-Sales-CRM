#!/usr/bin/env python3
"""Profit Per Sale CRM

Local desktop app for tracking products/parts, pricing, markup, tax, profit,
and generating invoice/receipt text plus Stripe payment-link payloads.
"""

from __future__ import annotations

import csv
import json
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_BG = '#0f172a'
PANEL_BG = '#111827'
TEXT = '#e5e7eb'
MUTED = '#94a3b8'
ACCENT = '#38bdf8'
BUTTON = '#1f2937'
ENTRY_BG = '#1f2937'
GOOD = '#14532d'
CARD_1 = '#1d4ed8'
CARD_2 = '#0f766e'
CARD_3 = '#7c3aed'
CARD_4 = '#b45309'

DATA_FILE = Path('sales_data.json')
STRIPE_CONFIG_FILE = Path('stripe_config.local.json')


@dataclass
class SaleRecord:
    id: str
    product: str
    customer: str
    cost: float
    sale_price: float
    markup_percent: float
    tax_percent: float
    quantity: int
    subtotal: float
    tax_amount: float
    total: float
    gross_profit: float
    status: str
    created_at: str
    notes: str


class ProfitSalesCRM:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title('Profit Per Sale CRM')
        self.root.geometry('1320x860')
        self.root.configure(bg=APP_BG)
        self.records: list[SaleRecord] = []
        self.selected_id: str | None = None
        self.last_document = ''
        self._set_icon_if_available()
        self._build_ui()
        self.load_data(silent=True)
        self.refresh_table()

    def _set_icon_if_available(self) -> None:
        icon = Path(__file__).with_name('app_icon.png')
        if icon.exists():
            try:
                photo = tk.PhotoImage(file=str(icon))
                self.root.iconphoto(True, photo)
                self._icon_ref = photo
            except Exception:
                pass

    def _button(self, parent, text, command, bold=False):
        return tk.Button(parent, text=text, command=command, bg=BUTTON, fg=TEXT, activebackground=ACCENT, activeforeground='black', relief='flat', padx=10, pady=6, font=('Segoe UI', 10, 'bold' if bold else 'normal'))

    def _card(self, parent, title, var, bg):
        frame = tk.Frame(parent, bg=bg, padx=12, pady=10)
        tk.Label(frame, text=title, bg=bg, fg=TEXT, font=('Segoe UI', 9, 'bold')).pack(anchor='w')
        tk.Label(frame, textvariable=var, bg=bg, fg='white', font=('Segoe UI', 18, 'bold')).pack(anchor='w', pady=(4, 0))
        return frame

    def _build_ui(self):
        tk.Label(self.root, text='Profit Per Sale CRM', font=('Segoe UI', 18, 'bold'), bg=APP_BG, fg=TEXT).pack(pady=(12, 4))
        tk.Label(self.root, text='Track part/product sales, profit, invoices, receipts, and Stripe-ready payment links.', font=('Segoe UI', 10), bg=APP_BG, fg=MUTED).pack(pady=(0, 10))

        cards = tk.Frame(self.root, bg=APP_BG)
        cards.pack(fill='x', padx=12, pady=(0, 10))
        self.sales_count_var = tk.StringVar(value='0')
        self.revenue_var = tk.StringVar(value='$0.00')
        self.profit_var = tk.StringVar(value='$0.00')
        self.avg_margin_var = tk.StringVar(value='0%')
        self._card(cards, 'Sales Records', self.sales_count_var, CARD_1).pack(side='left', fill='x', expand=True, padx=(0, 6))
        self._card(cards, 'Revenue', self.revenue_var, CARD_2).pack(side='left', fill='x', expand=True, padx=6)
        self._card(cards, 'Gross Profit', self.profit_var, CARD_3).pack(side='left', fill='x', expand=True, padx=6)
        self._card(cards, 'Average Margin', self.avg_margin_var, CARD_4).pack(side='left', fill='x', expand=True, padx=(6, 0))

        main = tk.Frame(self.root, bg=APP_BG)
        main.pack(fill='both', expand=True, padx=12)

        form = tk.Frame(main, bg=PANEL_BG, padx=12, pady=12)
        form.pack(side='left', fill='y', padx=(0, 8))
        right = tk.Frame(main, bg=APP_BG)
        right.pack(side='left', fill='both', expand=True)

        self.entries = {}
        fields = [
            ('Product / Part', 'product'),
            ('Customer', 'customer'),
            ('Cost', 'cost'),
            ('Sale Price', 'sale_price'),
            ('Markup %', 'markup_percent'),
            ('Tax %', 'tax_percent'),
            ('Quantity', 'quantity'),
        ]

        tk.Label(form, text='Sale Details', font=('Segoe UI', 12, 'bold'), bg=PANEL_BG, fg=TEXT).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        row = 1
        for label, key in fields:
            tk.Label(form, text=label, bg=PANEL_BG, fg=TEXT).grid(row=row, column=0, sticky='w', pady=4)
            e = tk.Entry(form, bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT, relief='flat', width=28)
            e.grid(row=row, column=1, sticky='ew', pady=4, padx=(8, 0))
            self.entries[key] = e
            row += 1

        tk.Label(form, text='Status', bg=PANEL_BG, fg=TEXT).grid(row=row, column=0, sticky='w', pady=4)
        self.status_var_form = tk.StringVar(value='Draft')
        self.status_combo = ttk.Combobox(form, textvariable=self.status_var_form, values=['Draft', 'Pending Payment', 'Paid', 'Cancelled'], state='readonly', width=24)
        self.status_combo.grid(row=row, column=1, sticky='ew', pady=4, padx=(8, 0))
        row += 1

        tk.Label(form, text='Notes', bg=PANEL_BG, fg=TEXT).grid(row=row, column=0, sticky='nw', pady=4)
        self.notes = tk.Text(form, height=6, width=28, bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT, relief='flat')
        self.notes.grid(row=row, column=1, sticky='ew', pady=4, padx=(8, 0))
        row += 1

        btns = tk.Frame(form, bg=PANEL_BG)
        btns.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(10, 4))
        self._button(btns, 'Add Sale', self.add_sale, bold=True).pack(side='left')
        self._button(btns, 'Update', self.update_sale).pack(side='left', padx=6)
        self._button(btns, 'Clear', self.clear_form).pack(side='left')
        row += 1

        docs = tk.Frame(form, bg=PANEL_BG)
        docs.grid(row=row, column=0, columnspan=2, sticky='ew', pady=6)
        self._button(docs, 'Generate Invoice', self.generate_invoice).pack(side='left')
        self._button(docs, 'Generate Receipt', self.generate_receipt).pack(side='left', padx=6)
        self._button(docs, 'Stripe Link Payload', self.generate_stripe_payload).pack(side='left')
        row += 1

        exports = tk.Frame(form, bg=PANEL_BG)
        exports.grid(row=row, column=0, columnspan=2, sticky='ew', pady=6)
        self._button(exports, 'Save JSON', self.save_json).pack(side='left')
        self._button(exports, 'Export CSV', self.export_csv).pack(side='left', padx=6)
        self._button(exports, 'Delete Sale', self.delete_sale).pack(side='left')
        row += 1

        misc = tk.Frame(form, bg=PANEL_BG)
        misc.grid(row=row, column=0, columnspan=2, sticky='ew', pady=6)
        self._button(misc, 'Save Document', self.save_document).pack(side='left')
        self._button(misc, 'Open Security Notes', self.show_security_notes).pack(side='left', padx=6)
        form.grid_columnconfigure(1, weight=1)

        controls = tk.Frame(right, bg=APP_BG)
        controls.pack(fill='x', pady=(0, 8))
        tk.Label(controls, text='Filter:', bg=APP_BG, fg=TEXT).pack(side='left')
        self.filter_var = tk.StringVar(value='All')
        self.filter_combo = ttk.Combobox(controls, textvariable=self.filter_var, values=['All', 'Draft', 'Pending Payment', 'Paid', 'Cancelled'], state='readonly', width=18)
        self.filter_combo.pack(side='left', padx=8)
        self.filter_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_table())
        self._button(controls, 'Reset Filter', self.reset_filter).pack(side='left')

        upper = tk.Frame(right, bg=APP_BG)
        upper.pack(fill='both', expand=True)
        lower = tk.Frame(right, bg=APP_BG)
        lower.pack(fill='both', expand=True, pady=(8, 0))

        tk.Label(upper, text='Sales Records', font=('Segoe UI', 11, 'bold'), bg=APP_BG, fg=TEXT).pack(anchor='w')
        cols = ('product', 'customer', 'sale_price', 'quantity', 'total', 'gross_profit', 'status')
        self.tree = ttk.Treeview(upper, columns=cols, show='headings', height=14)
        for col, width in [('product', 180), ('customer', 160), ('sale_price', 90), ('quantity', 70), ('total', 90), ('gross_profit', 100), ('status', 120)]:
            self.tree.heading(col, text=col.replace('_', ' ').title())
            self.tree.column(col, width=width, anchor='w')
        self.tree.pack(fill='both', expand=True, pady=(6, 0))
        self.tree.bind('<<TreeviewSelect>>', self.on_select)

        tk.Label(lower, text='Generated Document / Stripe Payload', font=('Segoe UI', 11, 'bold'), bg=APP_BG, fg=TEXT).pack(anchor='w')
        self.document = tk.Text(lower, bg=PANEL_BG, fg=TEXT, insertbackground=TEXT, relief='flat', wrap='word')
        self.document.pack(fill='both', expand=True, pady=(6, 0))

        style = ttk.Style()
        try:
            style.theme_use('default')
        except Exception:
            pass
        style.configure('Treeview', background=PANEL_BG, fieldbackground=PANEL_BG, foreground=TEXT, rowheight=26)
        style.configure('Treeview.Heading', background=BUTTON, foreground=TEXT)
        style.map('Treeview', background=[('selected', ACCENT)], foreground=[('selected', 'black')])

        self.status_line = tk.StringVar(value='Ready')
        tk.Label(self.root, textvariable=self.status_line, anchor='w', bg=APP_BG, fg=MUTED).pack(fill='x', padx=12, pady=(6, 10))

    def set_status(self, text: str):
        self.status_line.set(text)

    def parse_float(self, value: str, field: str) -> float:
        try:
            return float(value.strip() or 0)
        except ValueError:
            raise ValueError(f'{field} must be a valid number.')

    def parse_int(self, value: str, field: str) -> int:
        try:
            return int(value.strip() or 0)
        except ValueError:
            raise ValueError(f'{field} must be a whole number.')

    def build_record(self) -> SaleRecord | None:
        try:
            product = self.entries['product'].get().strip()
            customer = self.entries['customer'].get().strip()
            cost = self.parse_float(self.entries['cost'].get(), 'Cost')
            sale_price = self.parse_float(self.entries['sale_price'].get(), 'Sale Price')
            markup = self.parse_float(self.entries['markup_percent'].get(), 'Markup %')
            tax = self.parse_float(self.entries['tax_percent'].get(), 'Tax %')
            quantity = self.parse_int(self.entries['quantity'].get(), 'Quantity')
            status = self.status_var_form.get().strip()
            notes = self.notes.get('1.0', tk.END).strip()
        except ValueError as e:
            messagebox.showwarning('Invalid Input', str(e))
            return None

        if not product or not customer:
            messagebox.showwarning('Missing Info', 'Product/Part and Customer are required.')
            return None
        if quantity <= 0:
            messagebox.showwarning('Invalid Quantity', 'Quantity must be greater than zero.')
            return None

        subtotal = sale_price * quantity
        tax_amount = subtotal * (tax / 100)
        total = subtotal + tax_amount
        gross_profit = (sale_price - cost) * quantity
        record_id = self.selected_id or str(uuid.uuid4())
        created = datetime.utcnow().isoformat(timespec='seconds') + 'Z'
        return SaleRecord(record_id, product, customer, cost, sale_price, markup, tax, quantity, subtotal, tax_amount, total, gross_profit, status, created, notes)

    def add_sale(self):
        record = self.build_record()
        if not record:
            return
        self.records.append(record)
        self.save_local()
        self.refresh_table()
        self.clear_form()
        self.set_status(f'Added sale: {record.product}')

    def update_sale(self):
        if not self.selected_id:
            messagebox.showinfo('Select Sale', 'Select a sale first.')
            return
        record = self.build_record()
        if not record:
            return
        for i, existing in enumerate(self.records):
            if existing.id == self.selected_id:
                record.created_at = existing.created_at
                self.records[i] = record
                break
        self.save_local()
        self.refresh_table()
        self.set_status(f'Updated sale: {record.product}')

    def delete_sale(self):
        if not self.selected_id:
            messagebox.showinfo('Select Sale', 'Select a sale first.')
            return
        rec = next((r for r in self.records if r.id == self.selected_id), None)
        if not rec:
            return
        if not messagebox.askyesno('Delete Sale', f'Delete sale record for {rec.product}?'):
            return
        self.records = [r for r in self.records if r.id != self.selected_id]
        self.save_local()
        self.refresh_table()
        self.clear_form()
        self.set_status(f'Deleted sale: {rec.product}')

    def clear_form(self):
        for e in self.entries.values():
            e.delete(0, tk.END)
        self.status_var_form.set('Draft')
        self.notes.delete('1.0', tk.END)
        self.selected_id = None

    def on_select(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        rec = next((r for r in self.records if r.id == selected[0]), None)
        if not rec:
            return
        self.selected_id = rec.id
        mapping = {
            'product': rec.product,
            'customer': rec.customer,
            'cost': rec.cost,
            'sale_price': rec.sale_price,
            'markup_percent': rec.markup_percent,
            'tax_percent': rec.tax_percent,
            'quantity': rec.quantity,
        }
        for key, value in mapping.items():
            self.entries[key].delete(0, tk.END)
            self.entries[key].insert(0, str(value))
        self.status_var_form.set(rec.status)
        self.notes.delete('1.0', tk.END)
        self.notes.insert('1.0', rec.notes)
        self.set_status(f'Selected sale: {rec.product}')

    def filtered_records(self):
        filt = self.filter_var.get()
        return self.records if filt == 'All' else [r for r in self.records if r.status == filt]

    def update_stats(self):
        revenue = sum(r.total for r in self.records)
        profit = sum(r.gross_profit for r in self.records)
        margin = ((profit / revenue) * 100) if revenue else 0
        self.sales_count_var.set(str(len(self.records)))
        self.revenue_var.set(f'${revenue:,.2f}')
        self.profit_var.set(f'${profit:,.2f}')
        self.avg_margin_var.set(f'{margin:.1f}%')

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for rec in self.filtered_records():
            self.tree.insert('', tk.END, iid=rec.id, values=(rec.product, rec.customer, f'${rec.sale_price:,.2f}', rec.quantity, f'${rec.total:,.2f}', f'${rec.gross_profit:,.2f}', rec.status))
        self.update_stats()
        self.set_status(f'{len(self.filtered_records())} sale record(s) shown')

    def reset_filter(self):
        self.filter_var.set('All')
        self.refresh_table()

    def save_local(self):
        DATA_FILE.write_text(json.dumps([asdict(r) for r in self.records], indent=2), encoding='utf-8')

    def load_data(self, silent=False):
        if not DATA_FILE.exists():
            return
        try:
            raw = json.loads(DATA_FILE.read_text(encoding='utf-8'))
            self.records = [SaleRecord(**item) for item in raw]
        except Exception as e:
            if not silent:
                messagebox.showerror('Load Error', f'Could not load data: {e}')

    def get_selected_record(self):
        if not self.selected_id:
            messagebox.showinfo('Select Sale', 'Select a sale first.')
            return None
        return next((r for r in self.records if r.id == self.selected_id), None)

    def invoice_text(self, rec: SaleRecord):
        return f"""INVOICE\nDate: {rec.created_at}\nInvoice ID: {rec.id}\nCustomer: {rec.customer}\nProduct/Part: {rec.product}\nQuantity: {rec.quantity}\nUnit Price: ${rec.sale_price:,.2f}\nSubtotal: ${rec.subtotal:,.2f}\nTax ({rec.tax_percent:.2f}%): ${rec.tax_amount:,.2f}\nTotal Due: ${rec.total:,.2f}\nStatus: {rec.status}\nNotes: {rec.notes or '-'}\n"""

    def receipt_text(self, rec: SaleRecord):
        return f"""RECEIPT\nDate: {rec.created_at}\nReceipt ID: {rec.id}\nCustomer: {rec.customer}\nProduct/Part: {rec.product}\nQuantity: {rec.quantity}\nPaid Amount: ${rec.total:,.2f}\nGross Profit: ${rec.gross_profit:,.2f}\nThank you for your business.\n"""

    def generate_invoice(self):
        rec = self.get_selected_record()
        if not rec: return
        self.last_document = self.invoice_text(rec)
        self.document.delete('1.0', tk.END)
        self.document.insert(tk.END, self.last_document)
        self.set_status('Invoice generated')

    def generate_receipt(self):
        rec = self.get_selected_record()
        if not rec: return
        self.last_document = self.receipt_text(rec)
        self.document.delete('1.0', tk.END)
        self.document.insert(tk.END, self.last_document)
        self.set_status('Receipt generated')

    def generate_stripe_payload(self):
        rec = self.get_selected_record()
        if not rec: return
        payload = {
            'publishable_key': 'pk_live_XXXXXXXXXXXXXXXXXXXXXXXX',
            'price_id': 'price_XXXXXXXXXXXXXXXXXXXXXXXX',
            'customer_email': '__CUSTOMER_EMAIL__',
            'line_items': [
                {
                    'name': rec.product,
                    'quantity': rec.quantity,
                    'unit_amount_cents': int(round(rec.sale_price * 100)),
                }
            ],
            'metadata': {
                'sale_id': rec.id,
                'customer': rec.customer,
                'status': rec.status,
            },
            'note': 'Use secure local env/config values for real Stripe integration. Do not commit live keys.'
        }
        self.last_document = json.dumps(payload, indent=2)
        self.document.delete('1.0', tk.END)
        self.document.insert(tk.END, self.last_document)
        self.set_status('Stripe payload generated')

    def save_document(self):
        if not self.last_document.strip():
            messagebox.showinfo('Nothing to Save', 'Generate an invoice, receipt, or Stripe payload first.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Text files', '*.txt'), ('JSON files', '*.json'), ('All files', '*.*')], initialfile='document.txt')
        if not path:
            return
        Path(path).write_text(self.last_document, encoding='utf-8')
        self.set_status(f'Saved document: {path}')

    def save_json(self):
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON files', '*.json')], initialfile='profit_sales_records.json')
        if not path:
            return
        Path(path).write_text(json.dumps([asdict(r) for r in self.records], indent=2), encoding='utf-8')
        self.set_status(f'Exported JSON: {path}')

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files', '*.csv')], initialfile='profit_sales_records.csv')
        if not path:
            return
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(self.records[0]).keys()) if self.records else ['id','product','customer','cost','sale_price','markup_percent','tax_percent','quantity','subtotal','tax_amount','total','gross_profit','status','created_at','notes'])
            writer.writeheader()
            for r in self.records:
                writer.writerow(asdict(r))
        self.set_status(f'Exported CSV: {path}')

    def show_security_notes(self):
        notes = (
            'Security Notes\n\n'
            '- This repo should never include real Stripe secret keys.\n'
            '- Keep real payment config in stripe_config.local.json or environment variables.\n'
            '- Public GitHub version should only show placeholders like pk_live_XXXX or __CUSTOMER_EMAIL__.\n'
            '- Use sample/fake sales data only in the repo.\n'
        )
        self.document.delete('1.0', tk.END)
        self.document.insert(tk.END, notes)
        self.last_document = notes
        self.set_status('Security notes opened')


def main():
    root = tk.Tk()
    app = ProfitSalesCRM(root)
    root.mainloop()


if __name__ == '__main__':
    main()
