import slixmpp          # Biblioteca principal para XMPP
import logging          # Para el log de depuración
import getpass          # Para pedir la contraseña de forma segura
import os               # Para obtener variables de entorno (contraseña, para docker)
import ssl              # Para manejar certificados SSL
import ast
import math
import operator


def calcular(expresion):
    # Solo se admiten números y operaciones; nunca acceso a Python o sus variables.
    operaciones = {ast.Add: operator.add, ast.Sub: operator.sub,
                   ast.Mult: operator.mul, ast.Div: operator.truediv,
                   ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
                   ast.Pow: operator.pow}
    if len(expresion) > 200:
        raise ValueError("Expresión demasiado larga")
    arbol = ast.parse(expresion, mode="eval")
    if sum(1 for _ in ast.walk(arbol)) > 80:
        raise ValueError("Expresión demasiado compleja")

    def evaluar(nodo):
        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
            valor = nodo.value
        elif isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.UAdd, ast.USub)):
            valor = evaluar(nodo.operand) * (-1 if isinstance(nodo.op, ast.USub) else 1)
        elif isinstance(nodo, ast.BinOp) and type(nodo.op) in operaciones:
            a, b = evaluar(nodo.left), evaluar(nodo.right)
            if isinstance(nodo.op, ast.Pow) and abs(b) > 100:
                raise ValueError("Exponente demasiado grande")
            valor = operaciones[type(nodo.op)](a, b)
        else:
            raise ValueError("Solo operaciones aritméticas")
        if type(valor) not in (int, float) or not math.isfinite(valor) or abs(valor) > 1e100:
            raise ValueError("Resultado fuera de límites")
        return valor

    return evaluar(arbol.body)

# Esta es la sintaxis de herencia en Python
class MyBot(slixmpp.ClientXMPP):
    # El constructor vuelve a su forma original.
    def __init__(self, jid, password):
        super().__init__(jid, password)

        # Registrar los eventos y sus manejadores
        self.add_event_handler("session_start", self.callback_para_session_start)
        self.add_event_handler("message", self.callback_para_message)
        self.register_plugin("xep_0085")
        for estado in ("active", "composing", "paused", "inactive"):
            self.add_event_handler("chatstate_" + estado, self.callback_para_chatstate)

    async def callback_para_chatstate(self, event):
        estados = {"active": "está activo", "composing": "está escribiendo...",
                   "paused": "ha parado de escribir", "inactive": "está inactivo"}
        print(f"{event['from'].bare} {estados.get(event['chat_state'], event['chat_state'])}", flush=True)

    # Implementación de los callbacks (todos son tipo async)
    async def callback_para_session_start(self, event):
        print("Sesión iniciada!")
        self.send_presence()
        
        # get_roster() es una corutina por lo que hay que usar 'await'
        await self.get_roster()
        print("Roster recibido.")

    async def callback_para_message(self, event):
        recibido = event['body']
        print(f"Recibido un mensaje de tipo {event['type']} de {event['from']}")
        print(f"Que dice: {recibido}")

        if event["type"] == "chat" and recibido:
            msg = self.Message()
            msg["to"] = event["from"]
            msg["type"] = "chat"
            msg["body"] = f"¿{recibido}?"
            if recibido.startswith("="):
                try:
                    msg["body"] = str(calcular(recibido[1:]))
                except (ValueError, SyntaxError, ArithmeticError, RecursionError):
                    msg["body"] = "Error en la expresión"
            msg["chat_state"] = "active"
            msg.send()

# Programa principal
if __name__ == "__main__":
    # Depuración
    logging.basicConfig(level=logging.INFO,
                        format='%(levelname)-8s %(message)s')

    # Obtener credenciales
    jid = os.environ.get("JIDBOT", "bot@ingserv00")
    ip = os.environ.get("SERVIDOR", "localhost")
    port = 5222
    clave = os.environ.get("CLAVEBOT")
    if clave is None:
        clave = getpass.getpass("Contraseña: ")

    # Manejo del certificado. Hay que extraer una copia de la que se generó
    # en el servidor
    cert_file = os.environ.get("CERTIFICADO", "./etc/prosody/certs/ingserv00.crt")
    ssl_context = ssl.create_default_context()

    if os.path.exists(cert_file):
        print(f"Cargando certificado de confianza desde: {cert_file}")
        ssl_context.load_verify_locations(cert_file)
        
        # Desactivar la comprobación del nombre de host.
        # Esto es necesario porque el certificado es para 'ingservXX' pero conectamos a 'localhost'.
        print("Desactivando la comprobación de hostname.")
        ssl_context.check_hostname = False
    else:
        raise FileNotFoundError(f"Falta el certificado de confianza: {cert_file}")

    # Instanciar el bot
    client = MyBot(jid, clave)

    # Asignar el contexto SSL a la instancia del cliente
    client.ssl_context = ssl_context
    # Completar con registro del plugin
    
    # Conectar el bot al servidor
    client.connect((ip, port))
    
    # Iniciar el bucle de eventos.
    client.process(forever=True)
