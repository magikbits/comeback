import socket
import threading


BUFF_SIZE = 1024 # 1KB

def handle_client(conn, addr):
    try:
        while True:
            data = conn.recv(BUFF_SIZE)
            if not data:
                # EOF reached, Client stopped sending data
                break
            print(f"Received {len(data)} bytes")
            conn.sendall(data) # Echo Server
            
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