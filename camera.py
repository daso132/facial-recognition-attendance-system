import cv2
import threading
import socket
import base64
import struct

class communication:
    def __init__(self, serverIP):
        self.serverIP = serverIP
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def __del__(self):
        self.client_socket.close()

    def recv_until(self,expected_start):
        """Nhận dữ liệu từ socket cho đến khi bắt đầu bằng expected_start"""
        buffer = ''
        while True:
            try:
                data = self.client_socket.recv(1024).decode()
                if not data:
                    raise ConnectionError("Server đóng kết nối.")
                buffer += data
                print(f'buffer: {buffer}')
                if buffer.startswith(expected_start):
                    return buffer
            except UnicodeDecodeError:
                continue  # nếu bị lỗi do phân mảnh chuỗi Unicode, bỏ qua tạm thời


    def sendCommand(self, user, passw, comm):
        self.client_socket.connect((self.serverIP, 5001))  # Đổi IP/port tùy server
        rep = "authentication:"
        self.client_socket.sendall(rep.encode())
        self.recv_until("success")
        rep = comm
        self.client_socket.sendall(rep.encode())
        self.client_socket.close()
    
    def sendFace(self,user ,passw, id, img):
        print('herewego')
        self.client_socket.connect((self.serverIP, 5001))  # Đổi IP/port tùy server
        rep = "authentication:"
        self.client_socket.sendall(rep.encode())
        self.recv_until("success")
        rep = f"addFace:{id}"
        self.client_socket.sendall(rep.encode())
        self.recv_until("accept")
        self.client_socket.sendall(struct.pack('>I', len(img)))
        self.client_socket.sendall(img)
        self.client_socket.close()


class VideoCamera:
    def __init__(self,serverIP):
        self.serverIP = serverIP
        self.response = "connecting..."
        self.lock = threading.Lock()
        self.token = ""
        self.deviceInfo = []
        self.running = False

        # Luồng nhận dữ liệu từ server
    
    def start(self):
        self.video = cv2.VideoCapture(0)
        self.video.set(cv2.CAP_PROP_FPS, 10)
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client_socket.connect((self.serverIP, 5000))  # Đổi IP/port tùy server
        

    def set_token(self, token, type, version, location):
        self.token = token
        self.deviceInfo = [type, version, location]

    def __del__(self):
        self.video.release()
        self.client_socket.close()

    def stop(self):
        try:
            print("[camera] Dừng camera và socket.")
            self.running = False  # <-- yêu cầu thread dừng lại

            if self.video.isOpened():
                self.video.release()

            try:
                self.client_socket.shutdown(socket.SHUT_RDWR)
            except:
                pass
            self.client_socket.close()
        except Exception as e:
            print(f"[camera] Lỗi khi stop: {e}")




    def recv_until(self,expected_start):
        """Nhận dữ liệu từ socket cho đến khi bắt đầu bằng expected_start"""
        buffer = ''
        while True:
            try:
                data = self.client_socket.recv(1024).decode()
                if not data:
                    raise ConnectionError("Server đóng kết nối.")
                buffer += data
                print(f'buffer: {buffer}')
                if buffer.startswith(expected_start):
                    return buffer
            except UnicodeDecodeError:
                continue  # nếu bị lỗi do phân mảnh chuỗi Unicode, bỏ qua tạm thời

    def connect_server(self):
        self.running = True
        self.client_socket.sendall(f'authentication:{self.token}'.encode())
        self.recv_until('authenticated')
        rep = f'tokenInfo:{self.deviceInfo[0]},{self.deviceInfo[1]},{self.deviceInfo[2]}'
        self.client_socket.sendall(rep.encode())
        self.recv_until('approved')
        threading.Thread(target=self.receive_response, daemon=True).start()

    def send_image(self, img_bytes):
        """Gửi ảnh: 4 byte độ dài kích thước ảnh, sau đó kích thước, sau đó dữ liệu ảnh"""
        # Kích thước ảnh dưới dạng chuỗi, ví dụ: '12345'
        img_len_str = str(len(img_bytes)).encode()  # byte-encoded, ví dụ b'12345'
        img_len_size = len(img_len_str)             # số byte: ví dụ 5

        # 1. Gửi 4 byte: độ dài của trường kích thước ảnh
        self.client_socket.sendall(struct.pack('!I', img_len_size))

        # 2. Gửi chính trường kích thước ảnh (ví dụ b'12345')
        self.client_socket.sendall(img_len_str)

        # 3. Gửi dữ liệu ảnh thực tế
        self.client_socket.sendall(img_bytes)

    def get_frame(self):
        success, image = self.video.read()
        if not success:
            return None
        
        _, img_encoded = cv2.imencode('.jpg', image)
        img_bytes = img_encoded.tobytes()

        try:
            self.send_image(img_bytes)
        except Exception as e:
            with self.lock:
                self.response = f"Lỗi gửi: {e}"

        return img_bytes
    
    def get_respond(self):
        return self.response

    def receive_response(self):
        while self.running:
            try:
                data = self.client_socket.recv(1024)
                if not data:
                    break
                with self.lock:
                    self.response = data.decode()
            except (ConnectionResetError, OSError):
                break
            except Exception as e:
                print(f"[receive_response] lỗi: {e}")
                break

