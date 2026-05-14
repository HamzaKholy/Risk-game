import socket
import threading
import json
import sys
sys.path.append('..')
from shared.game_logic import create_initial_state, calculate_reinforcements, resolve_attack, check_winner, TERRITORIES

class RiskServer:
    def __init__(self, host='0.0.0.0', port=5555):
        self.host = host
        self.port = port
        self.clients = {}
        self.game_state = None
        self.players = []
        self.lock = threading.Lock()

    def start(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(5)
        print(f"Server started on port {self.port}")
        print("Waiting for players...")

        while True:
            conn, addr = server.accept()
            threading.Thread(target=self.handle_new_connection,
                        args=(conn, addr), daemon=True).start()

    def handle_new_connection(self, conn, addr):
        data = conn.recv(1024).decode()
        msg = json.loads(data)
        player_name = msg["name"]

        with self.lock:
            if len(self.players) >= 2:
                conn.close()
                return
            self.clients[player_name] = conn
            self.players.append(player_name)
            print(f"Player connected: {player_name}")

        while len(self.players) < 2:
            pass

        with self.lock:
            if self.game_state is None:
                self.game_state = create_initial_state(
                    self.players[0], self.players[1]
                )
                self.broadcast_state()

        self.handle_client(conn, player_name)

    def handle_client(self, conn, player_name):
        while True:
            try:
                data = conn.recv(4096).decode()
                if not data:
                    break
                msg = json.loads(data)
                self.process_action(player_name, msg)
            except:
                break

        print(f"Player disconnected: {player_name}")
        with self.lock:
            self.clients.pop(player_name, None)
            if player_name in self.players:
                self.players.remove(player_name)
            if len(self.players) == 0:
                self.game_state = None
                print("All players gone. Ready for new game.")

    def process_action(self, player_name, msg):
        with self.lock:
            if self.game_state["current_turn"] != player_name:
                self.send_to(player_name, {"type": "error",
                                        "message": "Sıra sende değil!"})
                return

            action = msg.get("action")

            if action == "reinforce":
                territory = msg["territory"]
                troops = msg["troops"]
                t_data = self.game_state["territories"][territory]

                if t_data["owner"] != player_name:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Bu bölge sana ait değil!"})
                    return

                t_data["troops"] += troops
                self.game_state["players"][player_name]["troops_to_place"] -= troops

                if self.game_state["players"][player_name]["troops_to_place"] <= 0:
                    self.game_state["phase"] = "attack"

                self.broadcast_state()

            elif action == "attack":
                from_t = msg["from"]
                to_t = msg["to"]
                atk_dice = msg["dice"]

                from_data = self.game_state["territories"][from_t]
                to_data = self.game_state["territories"][to_t]

                if from_data["owner"] != player_name:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Bu bölge sana ait değil!"})
                    return
                if to_data["owner"] == player_name:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Kendi bölgenize saldıramazsınız!"})
                    return
                if to_t not in TERRITORIES[from_t]["neighbors"]:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Bu bölgeye saldıramazsın!"})
                    return

                from shared.game_logic import roll_dice, resolve_attack
                def_dice_count = min(2, to_data["troops"])
                atk_rolls = roll_dice(atk_dice)
                def_rolls = roll_dice(def_dice_count)

                atk_loss, def_loss = resolve_attack(atk_rolls, def_rolls)
                from_data["troops"] -= atk_loss
                to_data["troops"] -= def_loss

                result = {
                    "type": "attack_result",
                    "from": from_t,
                    "to": to_t,
                    "attacker_rolls": atk_rolls,
                    "defender_rolls": def_rolls,
                    "attacker_loss": atk_loss,
                    "defender_loss": def_loss,
                }

                if to_data["troops"] <= 0:
                    to_data["owner"] = player_name
                    to_data["troops"] = 1
                    from_data["troops"] -= 1
                    result["conquered"] = True
                else:
                    result["conquered"] = False

                winner = check_winner(self.game_state)
                if winner:
                    self.game_state["winner"] = winner
                    result["winner"] = winner

                self.broadcast(result)
                self.broadcast_state()

            elif action == "fortify":
                from_t = msg["from"]
                to_t = msg["to"]
                troops = msg["troops"]

                from_data = self.game_state["territories"][from_t]
                to_data = self.game_state["territories"][to_t]

                if from_data["owner"] != player_name or to_data["owner"] != player_name:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Her iki bölge de sana ait olmalı!"})
                    return
                if from_t == to_t or from_data["troops"] - troops < 1:
                    self.send_to(player_name, {"type": "error",
                                            "message": "Geçersiz hareket!"})
                    return

                from_data["troops"] -= troops
                to_data["troops"] += troops
                self.end_turn(player_name)
                self.broadcast_state()

            elif action == "end_turn":
                phase = self.game_state["phase"]
                if phase == "reinforcement":
                    self.game_state["players"][player_name]["troops_to_place"] = 0
                    self.game_state["phase"] = "attack"
                elif phase == "attack":
                    self.game_state["phase"] = "fortify"
                else:
                    self.end_turn(player_name)
                self.broadcast_state()

    def end_turn(self, player_name):
        other = [p for p in self.players if p != player_name][0]
        self.game_state["current_turn"] = other
        self.game_state["phase"] = "reinforcement"

        owned = [t for t, d in self.game_state["territories"].items()
                if d["owner"] == other]
        troops = calculate_reinforcements(owned)
        self.game_state["players"][other]["troops_to_place"] = troops

    def broadcast_state(self):
        msg = {"type": "state", "state": self.game_state}
        self.broadcast(msg)

    def broadcast(self, msg):
        data = json.dumps(msg).encode()
        for conn in self.clients.values():
            try:
                conn.send(data)
            except:
                pass

    def send_to(self, player_name, msg):
        data = json.dumps(msg).encode()
        try:
            self.clients[player_name].send(data)
        except:
            pass

if __name__ == "__main__":
    server = RiskServer()
    server.start()
