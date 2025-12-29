from SmartApi import SmartConnect
import pyotp
import time

# --- SETUP YOUR CREDENTIALS ---
API_KEY = "lM32gJip"
CLIENT_CODE = "AACC061861"
PASSWORD = "4727"
TOTP_SECRET = "K2PLCII7MQ67G7N65VTST6TK2E" # Get this from Angel One 'Enable External TOTP' settings

def get_nifty_ltp():
    # 1. Initialize and Login
    obj = SmartConnect(api_key=API_KEY)
    
    try:
        # Generate TOTP automatically
        token = pyotp.TOTP(TOTP_SECRET).now()
        session_data = obj.generateSession(CLIENT_CODE, PASSWORD, token)
        
        if session_data['status'] == False:
            print("Login Failed:", session_data['message'])
            return

        # 2. Fetch Nifty 50 Data
        # Exchange: NSE, Symbol: Nifty 50, Token: 99926000 (standard for Nifty Index)
        response = obj.ltpData("NSE", "Nifty 50", "99926000")
        
        if response['status']:
            ltp = response['data']['ltp']
            print(f"Current Nifty 50 Price: ₹{ltp}")
        else:
            print("Error fetching data:", response['message'])
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    get_nifty_ltp()