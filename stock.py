import pandas as pd
import requests
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import os
from io import StringIO
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# --- HELPER: ROBUST NETWORK SESSION ---
def create_session():
    session = requests.Session()
    # Retry 3 times. Wait 1s, then 2s, then 4s between tries.
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

# --- NASDAQ FUNCTION ---
def scan_nasdaq():
    try:
        url = "https://api.nasdaq.com/api/screener/stocks"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.nasdaq.com/"
        }
        params = {"tableonly": "true", "limit": 25, "offset": 0, "download": "true"} 
        
        # Use the robust session
        session = create_session()
        response = session.get(url, headers=headers, params=params, timeout=20)
        
        data = response.json()
        rows = data.get("data", {}).get("rows", [])
        
        df = pd.DataFrame(rows)
        df['lastsale'] = pd.to_numeric(df['lastsale'].astype(str).str.replace(r'[$,]', '', regex=True), errors='coerce') # convert to numeric and strip some expressions
        df['pctchange'] = pd.to_numeric(df['pctchange'].astype(str).str.replace('%', '', regex=False), errors='coerce')
        df.dropna(subset=['lastsale', 'pctchange'], inplace=True) # look for NaN in these columns "lastsale" , "pctchange"
        
        momentum = df[df['pctchange'] > 10].sort_values(by='pctchange', ascending=False).head(5)
        return momentum[['symbol', 'name', 'lastsale', 'pctchange']]
    except Exception as e:
        print(f"NASDAQ Error: {e}")
        return pd.DataFrame()

# --- NGX FUNCTION (With Retries) ---
def scan_ngx():
    try:
        url = "https://afx.kwayisi.org/ngx/"
        # Update User-Agent to look even more like a real PC
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        }
        
        print(f"Connecting to NGX at {url}...")
        session = create_session()
        # Increased timeout to 30 seconds
        response = session.get(url, headers=headers, timeout=30)
        
        html_data = StringIO(response.text)
        dfs = pd.read_html(html_data)
        
        ngx_data = None
        for i, df in enumerate(dfs):
            clean_cols = [c.strip().lower() for c in df.columns.astype(str)]
            if 'ticker' in clean_cols and 'price' in clean_cols:
                ngx_data = df
                ngx_data.columns = [c.strip() for c in ngx_data.columns]
                break
        
        if ngx_data is None: 
            return pd.DataFrame()

        ngx_data['Price'] = pd.to_numeric(ngx_data['Price'].astype(str).str.replace(',', '', regex=False), errors='coerce')
        ngx_data['Change'] = pd.to_numeric(ngx_data['Change'].astype(str).str.replace(r'[+%,]', '', regex=True), errors='coerce')
        
        movers = ngx_data.sort_values(by='Change', ascending=False).head(5)
        return movers[['Ticker', 'Name', 'Price', 'Change']]
        
    except Exception as e:
        print(f"NGX Error: {e}")
        return pd.DataFrame()

# --- EMAIL FUNCTION ---
def send_email(nasdaq_df, ngx_df):
    msg_body = f"MARKET SCAN REPORT - {datetime.now().strftime('%Y-%m-%d')}\n\n"
    
    msg_body += "--- 🇺🇸 NASDAQ TOP MOVERS ---\n"
    if not nasdaq_df.empty:
        msg_body += nasdaq_df.to_string(index=False)
    else:
        msg_body += "No data or Error."
        
    msg_body += "\n\n--- 🇳🇬 NGX TOP MOVERS ---\n"
    if not ngx_df.empty:
        msg_body += ngx_df.to_string(index=False)
    else:
        msg_body += "No data or Error."

    sender = os.environ.get('EMAIL_USER')
    password = os.environ.get('EMAIL_PASS')
    receiver = os.environ.get('EMAIL_RECEIVER')

    if not sender or not password:
        print("Skipping email: No credentials found.")
        print(msg_body)
        return

    msg = MIMEText(msg_body)
    msg['Subject'] = f"🚀 Market Alert: {datetime.now().strftime('%d %b')}"
    msg['From'] = sender
    msg['To'] = receiver

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender, password)
            server.send_message(msg)
        print("✅ Email Sent Successfully!")
    except Exception as e:
        print(f"❌ Email Failed: {e}")

if __name__ == "__main__":
    print("Starting Scan...")
    nasdaq = scan_nasdaq()
    ngx = scan_ngx()
    send_email(nasdaq, ngx)