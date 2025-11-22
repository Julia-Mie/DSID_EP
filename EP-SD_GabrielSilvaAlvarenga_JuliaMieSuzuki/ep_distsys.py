import socket
import math
import threading
import sys
import time
import random

class Node:
    
    def __init__(self, address, port, directory=None):
        self.address = address
        self.port = port
        self.sequence_number = 0
        self.default_ttl = 100
        self.neighbors =  set()
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.bind((self.address, self.port))
        
        self.neighbors_addresses = self.load_neighbors_addresses(directory) if directory else []   
        self.key_values = {}

        self.seen_messages = set()  # Initialize seen_messages as an empty set
        self.active_neighbor = None
        self.mother_node = None
        self.candidate_neighbors = None
        self.message_counts = {"FL": 0, "RW": 0, "BP": 0}
        self.hop_counts = {"FL": [], "RW": [], "BP": []}  # Lista para armazenar os saltos de cada tipo de busca
        self.running = True
        self.shutting_down = False  # Flag to indicate if the node is shutting down


    def load_neighbors_addresses(self, neighbors_file):
        neighbors_addresses = []
        if neighbors_file:
            with open(neighbors_file, 'r') as f:
                for line in f:
                    ip, port = line.strip().split(':')
                    neighbors_addresses.append((ip, int(port)))
        return neighbors_addresses


    def load_key_values(self, key_values_file):
        key_values = {}
        if key_values_file:
            with open(key_values_file, 'r') as f:
                for line in f:
                    key, value = line.strip().split(' ')
                    print(f"Adicionando par ({key}, {value}) na tabela local")
                    key_values[key] = value
        return key_values

    #listar para set()
    def list_neighbors(self):
        neighbors_list = list(self.neighbors_addresses)
        print(f"Há {len(neighbors_list)} vizinhos na tabela:")
        for i, neighbor in enumerate(neighbors_list):
            print(f"[{i}] {f"{neighbor[0]}:{neighbor[1]}"}")
        return neighbors_list

    def send_hello(self, neighbor):
        self.sequence_number += 1
        message = f"{self.address}:{self.port} {self.sequence_number} 1 HELLO"
        self.send_message(neighbor, message)
    
    def handle_hello(self, message, addr):
        origin = message.split()[0]
        if origin not in self.neighbors and addr in self.neighbors_addresses:
            self.neighbors.add(addr)
            print(f"Adicionando vizinho na tabela: {origin}")
        else:
            print(f"Vizinho já está na tabela: {origin}")
    
    def send_message(self, neighbor, message):
        try:
            print(f"Encaminhando mensagem \"{message}\" para {neighbor}")
            neighbor_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            neighbor_socket.setblocking(False)  # Define o socket como não bloqueante
            neighbor_socket.connect_ex(neighbor)  # Conecta ao vizinho
            #neighbor_socket.connect(neighbor)
            neighbor_socket.sendall(message.encode())
            print(f"Envio feito com sucesso: \"{message}\"")
            neighbor_socket.close()
        except Exception as e:
            print(f"Erro ao enviar mensagem para {neighbor}: {e}")

 

    def search_flooding(self, key):
        if key in self.key_values:
            print(f"Chave já está na tabela:\n\tChave: {key}\t Valor: {self.key_values[key]}")
        else:
            self.sequence_number += 1
            message = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} SEARCH FL {self.port} {key} 1"
            origin = f"{self.address}:{self.port}"
            id_seen = (origin, self.sequence_number)
            print(id_seen)
            self.seen_messages.add(id_seen)
            for neighbor in self.neighbors_addresses:
                key_found = self.handle_search_flooding(message.split(), neighbor)
                if key_found:
                    break
                self.send_message(neighbor, message)

    def handle_search_flooding(self, parts, addr):
        origin, seqno, ttl, _, _, last_hop_port, key, hop_count = parts
        ttl = int(ttl)  # Convertendo ttl para inteiro
        hop_count = int(hop_count)  # Convertendo hop_count para inteiro
        last_hop_port = int(last_hop_port)

        message_id = (origin, seqno)
        if message_id in self.seen_messages:
            print("Flooding: Mensagem repetida")
            return False
        else:
            self.seen_messages.add(message_id)

        if key in self.key_values:
            print(f"Chave encontrada!")
            message = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} VAL FL {key} {self.key_values[key]} {hop_count}"
            self.send_message((origin.split(':')[0], int(origin.split(':')[1])), message)
            return True
        else:
            if (ttl-1) == 0:
                print("TTL igual a zero, descartando mensagem")
                return False
            for neighbor in self.neighbors_addresses:
                if neighbor[1] != last_hop_port:
                    message = f"{origin} {seqno} {ttl-1} SEARCH FL {self.port} {key} {hop_count+1}"
                    self.send_message(neighbor, message)
            return False

    def handle_val(self, parts):
        _, _, _, _, mode, key, value, hop_count = parts
        print(f"\nValor encontrado!:\n\tchave: {key}\n\tvalor: {value}\n\tcom {hop_count} saltos")
        self.message_counts[mode] += 1
        self.hop_counts[mode].append(int(hop_count))  # Adiciona o salto à lista correspondente ao tipo de busca
    
    
    
    def search_random_walk(self, key):
        if key in self.key_values:
            print(f"Chave já está na tabela:\n\tChave: {key}\t Valor: {self.key_values[key]}")
        else:
            self.sequence_number += 1
            neighbor = random.choice(list(self.neighbors_addresses))
            message = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} SEARCH RW {self.port} {key} 1"
            self.send_message(neighbor, message)


    def handle_search_random_walk(self, parts, addr):
        origin, seqno, ttl, _, _, last_hop_port, key, hop_count = parts
        ttl = int(ttl)  # Convertendo ttl para inteiro
        hop_count = int(hop_count)  # Convertendo hop_count para inteiro
        
        if key in self.key_values:
            message = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} VAL RW {key} {self.key_values[key]} {hop_count}"
            print(f"Chave encontrada!")
            self.send_message((addr[0], int(origin.split(':')[1])), message)
            return
        if ttl-1 == 0:
            print("TTL igual a zero, descartando mensagem")
            return
        
        self.seen_messages.add((origin, seqno))
        self.message_counts["RW"] += 1

        if not self.neighbors_addresses:
            print("Nenhum vizinho disponível para encaminhar a mensagem.")
            return

         # Lista de vizinhos menos o salto anterior
        potential_neighbors = [neighbor for neighbor in self.neighbors_addresses if neighbor != (addr[0], int(last_hop_port))]
            
        if not potential_neighbors:
            #print("Nenhum vizinho disponível além do último salto.")
            potential_neighbors = [(addr[0], int(last_hop_port))]
            
        neighbor = random.choice(potential_neighbors)
        message = f"{origin} {seqno} {ttl-1} SEARCH RW {self.port} {key} {hop_count+1}"
        self.send_message(neighbor, message)
      
            
    def start_depth_search(self, key):
        if key in self.key_values:
            print(f"Chave já está na tabela:\n\tChave: {key}\t Valor: {self.key_values[key]}")
            return
        else:
            self.sequence_number+=1
            self.mother_node = (self.address, self.port)  # Ajuste para armazenar um endereço completo (tuple)
            msg = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} SEARCH BP {self.port} {key} 1"
            self.candidate_neighbors = self.neighbors_addresses.copy()
            next_node = random.choice(self.candidate_neighbors)  # Seleciona um vizinho candidato
            self.active_neighbor = next_node
            self.candidate_neighbors.remove(next_node)  # Remove o vizinho selecionado da lista de candidatos
            self.send_message(next_node, msg)


        
    def handle_search_depth(self, parts, addr):
        origin, seqno, ttl, _, mode, last_hop_port, key, hop_count = parts
        ttl = int(ttl)
        hop_count = int(hop_count)
        last_hop_port = int(last_hop_port)

        # Se a chave buscada está na tabela local
        if key in self.key_values:
            print(f"Chave encontrada!")
            message = f"{self.address}:{self.port} {self.sequence_number} {self.default_ttl} VAL BP {key} {self.key_values[key]} {hop_count}"
            self.send_message((addr[0], int(origin.split(':')[1])), message)
            return

        # Se o TTL da mensagem é zero
        if ttl == 0:
            print("TTL igual a zero, descartando mensagem")
            return

        message_id = (origin, seqno) # O envio de mensagens anteriores não deve interferir na decisão do caminho das novas
        if message_id not in self.seen_messages:
            self.mother_node = None
            self.active_neighbor = None
            self.candidate_neighbors = None
            self.seen_messages.add(message_id)


        # Inicializa o nó mãe e a lista de vizinhos candidatos
        if self.mother_node is None:
            self.mother_node = (addr[0], last_hop_port)
        if self.candidate_neighbors is None:
            self.candidate_neighbors = set(self.neighbors_addresses)
            self.candidate_neighbors.remove((addr[0], last_hop_port))
            # Remove o nó que enviou a mensagem da lista de vizinhos candidatos
            

        # Verifica as condições especiais
        if self.mother_node == (self.address, self.port) and self.active_neighbor == (addr[0], last_hop_port) and not self.candidate_neighbors:
            # A execução do algoritmo chegou ao fim
            print(f"BP: Não foi possível localizar a chave {key}")
            return
        elif self.active_neighbor and self.active_neighbor != (addr[0], last_hop_port):
            # Um ciclo foi detectado
            print("BP: Ciclo detectado, devolvendo a mensagem...")
            next_node = (addr[0], last_hop_port)
        elif not self.candidate_neighbors:
            # Todos os vizinhos já foram consultados
            print("BP: Nenhum vizinho encontrou a chave, retrocedendo...")
            next_node = self.mother_node
        else:
            # Escolhe um vizinho candidato aleatoriamente e encaminha a mensagem
            next_node = random.choice(list(self.candidate_neighbors))
            self.active_neighbor = next_node
            self.candidate_neighbors.remove(next_node)

        # Incrementa o contador de saltos
        hop_count += 1

        # Monta a mensagem
        msg = f"{origin} {seqno} {ttl - 1} SEARCH BP {self.port} {key} {hop_count}"

        # Envia a mensagem
        self.send_message(next_node, msg)




            
    def handle_message(self, message, conn, addr):
        try:
            parts = message.split(' ')
            print(f"Mensagem recebida: \"{message}\"")
            parts = message.split()
            if len(parts) < 4:
                print(f"Mensagem mal formatada: \"{message}\"")
                return
            operation = parts[3]
            if operation == "HELLO":
                self.handle_hello(message, addr)
            elif operation == "SEARCH":
                mode = parts[4]
                if mode in self.message_counts:  # Verifica se o tipo de busca é reconhecido
                    self.message_counts[mode] += 1  # Incrementa o contador do tipo de busca recebida
                    if mode == "FL":
                        self.handle_search_flooding(parts, addr)
                    elif mode == "RW":
                        self.handle_search_random_walk(parts, addr)
                    elif mode == "BP":
                        self.handle_search_depth(parts, addr)
                    else:
                        print(f"Tipo de busca não reconhecido: {mode}")
            elif operation == "VAL":
                self.handle_val(parts)  # Chama o método para lidar com mensagens VAL
            elif operation == "BYE":
                self.handle_bye(parts, addr)
            else:
                print(f"Comando desconhecido: {operation}")

        except Exception as e:
            print(f"Erro ao receber a mensagem: {e}")

        
                    

    def update_stats(self):
        print("Estatísticas")
        for mode in ["FL", "RW", "BP"]:
            print(f"\tTotal de mensagens de {mode} vistas: {self.message_counts[mode]}")
            if self.hop_counts[mode]:
                avg_hops = sum(self.hop_counts[mode]) / len(self.hop_counts[mode])
                variance = sum((x - avg_hops) ** 2 for x in self.hop_counts[mode]) / len(self.hop_counts[mode])
                std_dev = math.sqrt(variance)
                print(f"\tMédia de saltos até encontrar destino por {mode}: {avg_hops} ({std_dev})")
            else:
                print(f"\tMédia de saltos até encontrar destino por {mode}: N/A (nenhum salto registrado)")


    def handle_connection(self, conn, addr):
        try:
            while self.running:
                message = conn.recv(1024).decode()
                if not message:
                    break
                self.handle_message(message=message, conn=conn, addr=addr)
        except Exception as e:
            print(f"Erro ao lidar com a conexão de {addr}: {e}")
        finally:
            conn.close()


    def shutdown(self):
        self.running = False
        # Aguardar até que todas as threads de escuta terminem
        for thread in threading.enumerate():
            if thread != threading.current_thread():
                thread.join()

        self.socket.close()  # Fecha o socket


    def listen(self):
        self.socket.listen()
        while self.running:
            conn, addr = self.socket.accept()
            #print(f"Conexão com {addr} estabelecida")
            threading.Thread(target=self.handle_connection, args=(conn, addr)).start()
   
            
    def send_bye(self, neighbor):
        self.sequence_number += 1
        message = f"{self.address}:{self.port} {self.sequence_number} 1 BYE"
        self.send_message(neighbor, message)
    

    def handle_bye(self, message, addr):
        origin = message[0]
        print(message[0])
        #orig_ne = f"({message[0].split(':')[0]}, {int(message[0].split(':')[1])})"
        if (message[0].split(':')[0], int(message[0].split(':')[1])) in self.neighbors_addresses:
            print(f"Removendo vizinho {origin}")
            self.neighbors_addresses.remove((message[0].split(':')[0], int(message[0].split(':')[1])))


def main():    
    try:

        if len(sys.argv) < 2:
            print("Uso: ./ep_distsys <endereco>:<porta> [vizinhos.txt] [lista_chave_valor.txt]")
            sys.exit(1)

        address, port = sys.argv[1].split(':')
        node = Node(address, int(port), sys.argv[2])
        print(f"Servidor criado: {node.address}:{node.port}\n")  

        time.sleep(1)

        threading.Thread(target=node.listen).start() #Espera por conexões de outros nós / Aceita conexões que forem requisitadas
        for neighbor_id in node.neighbors_addresses:
            try:
                print(f"Tentando adicionar vizinho: {neighbor_id}")
                node.send_hello(neighbor_id)
            except ConnectionRefusedError:
                print(f"\tErro ao conectar!")
                
        if sys.argv[3]:
            node.key_values = node.load_key_values(sys.argv[3])         


        while True:
            # Solicitação de comando ao usuário
            command = input("Escolha o comando\n[0] Listar vizinhos\n[1] HELLO\n[2] SEARCH (flooding)\n[3] SEARCH (random walk)\n[4] SEARCH (busca em profundidade)\n[5] Estatisticas\n[6] Alterar valor padrao de TTL\n[9] Sair\n")
            if command == '0':
                neighbors_list = node.list_neighbors()
            if command == '1':
                neighbors_list = node.list_neighbors()
                neighbor_index = int(input("Digite o número do vizinho para enviar HELLO: "))
                node.send_hello(neighbors_list[neighbor_index])
            if command == '2':
                print("Digite a chave a ser buscada: ")
                key = input()
                node.search_flooding(key)
            if command == '3':
                key = input("Digite a chave a ser buscada: ")
                node.search_random_walk(key)
            if command == '4':
                key = input("Digite a chave a ser buscada: ")
                node.start_depth_search(key)
            if command == '5':
                node.update_stats()
            if command == '6':
                ttl = int(input("Digite o novo valor padrão de TTL: "))
                node.default_ttl = ttl
            if command == '9':
                print("Saindo...")
                for neighbor in node.neighbors_addresses:
                    print(neighbor)
                    node.send_bye(neighbor)
                time.sleep(1)
                node.shutdown()  # Encerra cada nó após enviar BYE
                break  # Sair do loop while
    
        sys.exit(1)   
    except Exception as e:
        print(f"Ocorreu um erro: {e}")
    finally:
        print("Programa encerrado.")
        

if __name__ == "__main__":
    main()
    