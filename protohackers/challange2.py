import socket
import threading
import io


MESSAGE_SIZE = 9 # 9 bytes

def parse_data(data):
    try:
        type = data.read(1)
        if not type or type not in [b'I', b'Q']:
            return None

        left = data.read(4)
        right = data.read(4)

        # Convert to int (signed 32-bit)
        left = int.from_bytes(left, 'big', signed=True)
        right = int.from_bytes(right, 'big', signed=True)

        result = {
            "type": type,
            "left": left,
            "right": right
        }
        print(f"DEBUG: Got data {result}")
        return result
    except Exception as e:
        print(f"Error parsing type: {e}")
        return None

def handle_client(conn, addr):
    timestamps = []  # Per-connection timestamp list
    try:
        buff = b""
        while True:
            chunk = conn.recv(MESSAGE_SIZE)
            if not chunk:
                break
            buff += chunk
            if len(buff) < MESSAGE_SIZE:
                continue
            raw_data = buff[:MESSAGE_SIZE]
            buff = buff[MESSAGE_SIZE:]
            print(f"Received: {raw_data}")
            data = parse_data(io.BytesIO(raw_data))
            if not data:
                conn.sendall(b'\x00')
                continue
            
            if data["type"] == b'I':
                timestamps.append((data["left"], data["right"]))
                print(f"DEBUG: Inserted timestamp ({data['left']}, {data['right']}). Total timestamps: {len(timestamps)}")
            else:
                sum = 0
                count = 0
                for left, right in timestamps:
                    if data['left'] <= left <= data['right']:
                        sum += right
                        count += 1
                if count == 0:
                    # send 0 as 4-byte integer
                    avg = 0
                else:
                    # send sum / count
                    avg = int(sum / count)
                print(f"DEBUG: Query {data['left']} - {data['right']}. Sum: {sum}, Count: {count}, Avg: {avg}")
                conn.sendall(avg.to_bytes(4, 'big', signed=True))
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