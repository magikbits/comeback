import json
import socket
import math
import threading

from decimal import Decimal

def isPrime(n):
    # Check if less than 2
    if n < 2:
        return False

    # Check if it's a whole number (for Decimal/float inputs)
    # Convert to int first to avoid Decimal modulo issues
    try:
        n_int = int(n)
        # Check if conversion lost precision (i.e., it was a float)
        if Decimal(n_int) != n:
            return False
    except (ValueError, OverflowError):
        return False

    n = n_int

    if n == 2: return True
    if n % 2 == 0: return False # This instantly handles your 50-digit even number!

    # math.isqrt is the secret for large numbers
    limit = math.isqrt(n) + 1
    for i in range(3, limit, 2):
        if n % i == 0:
            return False
    return True

def handle_request(line):
    try:
        # Parse JSON - use Decimal for all numbers to preserve precision
        data = json.loads(line, parse_float=Decimal, parse_int=Decimal)

        # Must be a dict/object
        if not isinstance(data, dict):
            return {"error": "malformed"}

        m = data.get("method")
        n = data.get("number")

        # Method must be "isPrime"
        if m != "isPrime":
            return {"error": "malformed"}

        # Number must exist and be a number (Decimal after parsing)
        if n is None:
            return {"error": "malformed"}

        # Check if number is a Decimal (not bool, not string)
        # Note: parse_int=Decimal converts ints to Decimal, but bools stay as bool
        if not isinstance(n, Decimal):
            return {"error": "malformed"}

        return {"method": "isPrime", "prime": isPrime(n)}

    except Exception as e:
        print(f"Error parsing: {e}")
        return {"error": "malformed"}
    
def handle_client(conn, addr):
    try:
        with conn.makefile('r') as reader:
            while True:
                line = reader.readline()
                if not line:
                    break
                print(f"Received: {line.strip()}")
                response = handle_request(line)
                print(f"Response: {response}")
                conn.sendall(json.dumps(response).encode() + b'\n')
    finally:
        conn.close()
        print("Closed connection to " + addr[0] + ':' + str(addr[1]))

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 12345))
    server.listen(5)
    
    print('Server listening on port 12345...')
    
    while True:
        conn, addr = server.accept()
        print('New connection from ' + addr[0] + ':' + str(addr[1]))
        thread = threading.Thread(target=handle_client, args=(conn, addr))
        thread.start()

if __name__ == '__main__':
    start_server()