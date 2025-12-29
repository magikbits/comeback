import websocket # pip install websocket-client
import json
import sys

# Coinbase Exchange WebSocket (Usually accessible globally)
SOCKET = "wss://ws-feed.exchange.coinbase.com"

def on_open(ws):
    sys.stderr.write("### Connected to Coinbase Real-Time Stream ###\n")
    
    # Subscribe to BTC-USD trade matches
    subscribe_message = {
        "type": "subscribe",
        "product_ids": ["BTC-USD"],
        "channels": ["matches"]
    }
    ws.send(json.dumps(subscribe_message))

def on_message(ws, message):
    data = json.loads(message)
    
    # Coinbase sends various message types. We only want 'match' (execution)
    if data.get('type') == 'match':
        try:
            price = float(data['price'])
            qty = float(data['size'])
            symbol_id = 101 # BTC ID
            
            # PRINT to stdout (This flows into the C++ Engine)
            print(f"{symbol_id} {price} {qty}", flush=True)
            
        except KeyError:
            pass

def on_error(ws, error):
    sys.stderr.write(f"Error: {error}\n")

def on_close(ws, close_status_code, close_msg):
    sys.stderr.write("### Connection Closed ###\n")

if __name__ == "__main__":
    ws = websocket.WebSocketApp(SOCKET,
                                on_open=on_open,
                                on_message=on_message,
                                on_error=on_error,
                                on_close=on_close)
    ws.run_forever()