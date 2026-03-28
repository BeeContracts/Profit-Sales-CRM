# Build a Windows .exe for Profit Per Sale CRM

## 1) Open terminal in the project folder

```bash
cd path\to\profit-sales-crm
```

## 2) Optional virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate
```

## 3) Install PyInstaller

```bash
pip install pyinstaller
```

## 4) Build the .exe

```bash
pyinstaller --onefile --windowed --name ProfitSalesCRM --icon app_icon.ico profit_sales_crm.py
```

## 5) Finished executable

```bash
dist\ProfitSalesCRM.exe
```
