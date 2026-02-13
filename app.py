from flask import Flask, render_template, request, session, redirect, url_for, send_file
import json
import pandas as pd
from io import BytesIO, StringIO

app = Flask(__name__)
app.secret_key = 'devkey123!@#'

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return 'No file uploaded', 400
        file = request.files['file']
        if file.filename == '':
            return 'No file selected', 400
        try:
            data = parse_uploaded_file(file)
            session['data'] = data
            return redirect(url_for('overview'))
        except ValueError as e:
            return str(e), 400
        except Exception as e:
            return f'Error processing file: {str(e)}', 500
    return render_template('index.html')

def parse_uploaded_file(file):
    """Parse uploaded file into list of dicts supporting JSON, CSV/TXT, XLSX."""
    filename = file.filename
    if not filename:
        raise ValueError("No filename")
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    content = file.read()
    try:
        if ext == 'json':
            data = json.loads(content.decode('utf-8'))
        elif ext in ('csv', 'txt'):
            df = pd.read_csv(StringIO(content.decode('utf-8')))
            data = df.to_dict('records')
        elif ext == 'xlsx':
            df = pd.read_excel(BytesIO(content), engine='openpyxl')
            data = df.to_dict('records')
        else:
            raise ValueError(f"Unsupported file type: {ext}")
        if isinstance(data, dict):
            data = [data]
        return data
    except Exception as e:
        raise ValueError(f"Parse error: {str(e)}")


@app.route('/overview')
def overview():
    data = session.get('data', [])
    if not data:
        return render_template('overview.html', data=[], total=0, avg_price=0)
    df = pd.DataFrame(data)
    df['price'] = pd.to_numeric(df['price'].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
    total = len(df)
    avg_price = df['price'].mean().round(0) if len(df['price'].dropna()) > 0 else 0
    data_clean = df.to_dict('records')
    return render_template('overview.html', data=data_clean, total=total, avg_price=avg_price)

@app.route('/cards')
def cards():
    data = session.get('data', [])
    if not data:
        with open('sample_cars.json', 'r') as f:
            data = json.load(f)
        session['data'] = data
    df = pd.DataFrame(data)
    df['price'] = pd.to_numeric(df['price'].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
    data_clean = df.to_dict('records')
    return render_template('results.html', data=data_clean)

def extract_brand(title):
    """Extract car brand from title field."""
    if not title:
        return "Unknown"
    # Handle formats like "Stellantis - PEUGEOT 301 - 2023"
    if " - " in title:
        parts = title.split(" - ")
        for part in parts:
            part = part.strip()
            # Check if this part looks like a car brand (not a year or model number)
            if part and not part.isdigit() and len(part) > 1 and not part.startswith("20"):
                return part
    # Handle formats like "Mercedes Classe E 220 Diesel"
    # Take first word if no dashes
    first_word = title.strip().split()[0] if title.strip() else "Unknown"
    return first_word

@app.route('/graphs')
def graphs():
    data = session.get('data', [])
    if not data:
        with open('sample_cars.json', 'r') as f:
            data = json.load(f)
        session['data'] = data
    df = pd.DataFrame(data)
    df['price'] = pd.to_numeric(df['price'].astype(str).str.replace(r'[^\d\.]', '', regex=True), errors='coerce')
    # Extract brand from title if 'make' doesn't exist
    if 'make' not in df.columns and 'title' in df.columns:
        df['make'] = df['title'].apply(extract_brand)
    avg_by_brand = {}
    brands_count = {}
    top_sellers = {}
    # Group by 'make' (car brand)
    if 'make' in df.columns:
        avg_by_brand = df.groupby('make')['price'].mean().round(2).to_dict()
        brands_count = df['make'].value_counts().to_dict()
    if 'seller' in df.columns:
        top_sellers = df['seller'].value_counts().head(10).to_dict()
    prices = df['price'].dropna().tolist()
    return render_template('graphs.html', avg_by_brand=avg_by_brand, prices=prices, brands_count=brands_count, top_sellers=top_sellers)

@app.route('/clear')
def clear():
    session.pop('data', None)
    return redirect(url_for('index'))

@app.route('/sample_cars.json')
def sample_data():
    return send_file('sample_cars.json')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')