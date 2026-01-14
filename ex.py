import requests
import json

# 1. The Target
date = "2026-01-13" # YYYY-MM-DD
url = f"https://www.sofascore.com/api/v1/sport/basketball/scheduled-events/{date}"

# 2. The Camouflage (Critical for SofaScore)
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.sofascore.com/",
    "Origin": "https://www.sofascore.com",
    "Cache-Control": "max-age=0",
    "Accept-Language": "en-US,en;q=0.9",
}

print(f"Targeting: {url}...\n")

try:
    response = requests.get(url, headers=headers, timeout=10)
    
    # 3. The Status Check
    if response.status_code == 200:
        data = response.json()
        events = data.get('events', [])
        
        print(f"SUCCESS. Found {len(events)} events.")
        
        if events:
            first_event = events[0]
            print("\n--- SAMPLE DATA (First Event) ---")
            
            # SofaScore Structure Extraction
            # They nest teams inside 'homeTeam' and 'awayTeam' dictionaries
            home = first_event.get('homeTeam', {}).get('name', 'Unknown')
            away = first_event.get('awayTeam', {}).get('name', 'Unknown')
            tournament = first_event.get('tournament', {}).get('name', 'Unknown')
            status = first_event.get('status', {}).get('description', 'Unknown')
            
            print(f"Tournament: {tournament}")
            print(f"Match: {home} vs {away}")
            print(f"Status: {status}")
            print(f"ID: {first_event.get('id')}") # You need this ID to get details later
            
            print("\nRaw Keys Available:")
            print(list(first_event.keys()))
    
    elif response.status_code == 403:
        print("BLOCKED (403 Forbidden).")
        print("SofaScore detected the script. You likely need a 'cookie' header or better TLS fingerprinting.")
    else:
        print(f"FAILED: Status {response.status_code}")

except Exception as e:
    print(f"CRITICAL ERROR: {e}")