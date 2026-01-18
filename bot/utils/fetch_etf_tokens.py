"""
Fetch real ETF tokens from Angel One API

This script searches for ETF symbols and retrieves their actual tokens
from Angel One's search API.
"""

import logging
import sys
import os
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from SmartApi import SmartConnect
from config.angel_one_config import AngelOneConfig
import pyotp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# List of ETFs from the research
ETF_SYMBOLS = [
    "ALPHA", "ALPL30IETF", "AUTOBEES", "BANKBEES", "BFSI", "COMMOIETF",
    "CONSUMBEES", "CPSEETF", "EBBETF0433", "ESG", "FMCGIETF", "GILT5YBEES",
    "GOLDBEES", "HDFCSML250", "HEALTHY", "HNGSNGBEES", "ICICIB22", "INFRABEES",
    "ITBEES", "JUNIORBEES", "LOWVOLIETF", "LTGILTBEES", "MAFANG", "MAKEINDIA",
    "MID150BEES", "MIDCAP", "MIDSMALL", "MNC", "MOM100", "MOM30IETF",
    "MON100", "MONIFTY500", "MOREALTY", "MOVALUE", "NIF100BEES", "NIFTYBEES",
    "PHARMABEES", "PSUBNKBEES", "PVTBANIETF", "SDL26BEES", "SILVERBEES",
    "SMALLCAP", "TNIDETF"
]

def fetch_etf_tokens():
    """Fetch ETF tokens from Angel One API"""

    # Get Angel One credentials
    config = AngelOneConfig.from_env()

    # Initialize SmartConnect
    obj = SmartConnect(api_key=config.api_key)

    # Generate TOTP
    totp = pyotp.TOTP(config.totp_secret).now()

    # Login
    logger.info("Logging in to Angel One...")
    data = obj.generateSession(
        config.client_code,
        config.password,
        totp
    )

    if not data or 'data' not in data:
        logger.error("Failed to login to Angel One")
        return

    logger.info(f"✅ Logged in successfully as {config.client_code}")
    
    # Fetch tokens for each ETF
    etf_tokens = {}
    not_found = []
    
    for symbol in ETF_SYMBOLS:
        try:
            # Search for the symbol
            logger.info(f"Searching for {symbol}...")

            # Angel One search API
            search_result = obj.searchScrip("NSE", symbol)

            if search_result and 'data' in search_result and search_result['data']:
                # Find the -EQ (Equity) trading symbol (normal trading)
                # Avoid -BL (Blacklisted), -RL (Restricted), etc.
                eq_result = None
                for result in search_result['data']:
                    trading_symbol = result.get('tradingsymbol', '')
                    if trading_symbol.endswith('-EQ'):
                        eq_result = result
                        break

                # If no -EQ found, try to find the base symbol without suffix
                if not eq_result:
                    for result in search_result['data']:
                        trading_symbol = result.get('tradingsymbol', '')
                        if trading_symbol == symbol:
                            eq_result = result
                            break

                # If still not found, use first result as fallback
                if not eq_result:
                    eq_result = search_result['data'][0]
                    logger.warning(f"  ⚠️  No -EQ symbol found for {symbol}, using {eq_result.get('tradingsymbol')}")

                token = eq_result.get('symboltoken')
                trading_symbol = eq_result.get('tradingsymbol')
                exchange = eq_result.get('exch_seg', 'NSE')

                if token:
                    etf_tokens[symbol] = {
                        'token': token,
                        'exchange': exchange,
                        'trading_symbol': trading_symbol
                    }
                    logger.info(f"  ✅ Found: {symbol} -> Token: {token}, Trading Symbol: {trading_symbol}")
                else:
                    not_found.append(symbol)
                    logger.warning(f"  ❌ No token found for {symbol}")
            else:
                not_found.append(symbol)
                logger.warning(f"  ❌ Symbol not found: {symbol}")

            # Add delay to avoid rate limiting
            time.sleep(1.5)

        except Exception as e:
            not_found.append(symbol)
            logger.error(f"  ❌ Error searching {symbol}: {e}")
            # Add longer delay on error (likely rate limit)
            time.sleep(2)
    
    # Print summary
    print("\n" + "="*80)
    print("ETF TOKEN FETCH SUMMARY")
    print("="*80)
    print(f"Total ETFs: {len(ETF_SYMBOLS)}")
    print(f"Found: {len(etf_tokens)}")
    print(f"Not Found: {len(not_found)}")
    print("="*80)
    
    # Print Python dictionary format for easy copy-paste
    print("\n# Copy this to symbol_mapper.py:")
    print("ETF_MAPPINGS = {")
    for symbol, info in sorted(etf_tokens.items()):
        print(f'    "{symbol}": ("{info["token"]}", "{info["exchange"]}", "{info["trading_symbol"]}"),')
    print("}")
    
    if not_found:
        print("\n# ETFs not found:")
        for symbol in not_found:
            print(f"# {symbol}")
    
    # Save to file
    output_file = "etf_tokens.txt"
    with open(output_file, 'w') as f:
        f.write("# ETF Tokens from Angel One\n")
        f.write("# Format: SYMBOL -> (token, exchange, trading_symbol)\n\n")
        f.write("ETF_MAPPINGS = {\n")
        for symbol, info in sorted(etf_tokens.items()):
            f.write(f'    "{symbol}": ("{info["token"]}", "{info["exchange"]}", "{info["trading_symbol"]}"),\n')
        f.write("}\n")
        
        if not_found:
            f.write("\n# ETFs not found:\n")
            for symbol in not_found:
                f.write(f"# {symbol}\n")
    
    logger.info(f"\n✅ Tokens saved to {output_file}")
    
    return etf_tokens

if __name__ == "__main__":
    print("="*80)
    print("FETCHING ETF TOKENS FROM ANGEL ONE")
    print("="*80)
    print()
    
    tokens = fetch_etf_tokens()
    
    print("\n✅ Done! Check etf_tokens.txt for the complete list.")
    print("Copy the ETF_MAPPINGS dictionary to bot/utils/symbol_mapper.py")

