# client/network.py
import socket
import threading
import json

class NetworkClient:
    def __init__(self, host, port=5555):
        self.host = host
        self.port = port
        self.socket = None
        self.on_message = None  # callback function

    def connect(self, player_name):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            
            # أرسل اسم اللاعب
            msg = json.dumps({"name": player_name})
            self.socket.send(msg.encode())
            
            threading.Thread(target=self.receive_loop, 
                        daemon=True).start()
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def receive_loop(self):
        while True:
            try:
                data = self.socket.recv(4096).decode()
                if not data:
                    break
                msg = json.loads(data)
                if self.on_message:
                    self.on_message(msg)
            except:
                break

    def send_action(self, action_data):
        try:
            msg = json.dumps(action_data)
            self.socket.send(msg.encode())
        except Exception as e:
            print(f"Send failed: {e}")

    def reinforce(self, territory, troops):
        self.send_action({
            "action": "reinforce",
            "territory": territory,
            "troops": troops
        })

    def attack(self, from_territory, to_territory, dice):
        self.send_action({
            "action": "attack",
            "from": from_territory,
            "to": to_territory,
            "dice": dice
        })

    def fortify(self, from_territory, to_territory, troops):
        self.send_action({
            "action": "fortify",
            "from": from_territory,
            "to": to_territory,
            "troops": troops
        })

    def end_turn(self):
        self.send_action({"action": "end_turn"})

    def disconnect(self):
        if self.socket:
            self.socket.close()