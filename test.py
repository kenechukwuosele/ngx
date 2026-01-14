import requests
import json

# 1. Configuration
date = "20260110"
url = f"https://prod-cdn-mev-api.livescore.com/v1/api/app/date/basketball/{date}/1?countryCode=NG&locale=en"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Origin": "https://www.livescore.com",
    "Referer": "https://www.livescore.com/"
}

# 2. The Helper Function (The "Smart" Parser)
def get_team_name(team_data):
    """Handles both List and Dictionary team structures."""
    if isinstance(team_data, list) and len(team_data) > 0:
        return team_data[0].get('Nm', 'Unknown')
    elif isinstance(team_data, dict):
        return team_data.get('Nm', 'Unknown')
    return "Unknown"

# 3. Execution
try:
    response = requests.get(url, headers=headers, timeout=10)
    data = response.json()
    
    stages = data.get('Stages', [])
    print(f"BASKETBALL REPORT FOR {date}\n")

    for stage in stages:
        league_name = stage.get('Cnm', '')
        tourn_name = stage.get('Snm', '')
        print(f"=== {league_name} - {tourn_name} ===")
        
        for event in stage.get('Events', []):
            # Extract Names safely
            home = get_team_name(event.get('T1'))
            away = get_team_name(event.get('T2'))
            
            # Extract Scores
            h_score = event.get('Tr1', '0')
            a_score = event.get('Tr2', '0')
            status = event.get('Eps', 'NS')
            
            # Extract Quarters (Only if game has started/finished)
            quarters = ""
            if status in ['FT', 'AOT', '1Q', '2Q', '3Q', '4Q']:
                q1_h, q1_a = event.get('Tr1Q1', '-'), event.get('Tr2Q1', '-')
                q1 = f"Q1:{q1_h}-{q1_a}"
                
                q2_h, q2_a = event.get('Tr1Q2', '-'), event.get('Tr2Q2', '-')
                q2 = f"Q2:{q2_h}-{q2_a}" if q2_h != '-' else ""
                
                quarters = f"| {q1} {q2}"

            print(f"[{status}] {home} {h_score} - {a_score} {away} {quarters}")
        
        print("") # Spacer

except Exception as e:
    print(f"CRITICAL ERROR: {e}")