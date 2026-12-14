"""Comprobación de los experimentos del guion con dos clientes locales."""
import asyncio
import json
import os
import ssl
from pathlib import Path
from xml.etree import ElementTree as ET
import slixmpp


class Cliente(slixmpp.ClientXMPP):
    def __init__(self, usuario, clave):
        super().__init__(usuario + '@ingserv00/prueba', clave)
        self.register_plugin('xep_0085')
        self.register_plugin('xep_0071')
        self.ready = asyncio.Event()
        self.mensajes = asyncio.Queue()
        self.presencias = asyncio.Queue()
        self.xml = []
        self.ssl_context = ssl.create_default_context(cafile=os.environ['CERTIFICADO'])
        self.ssl_context.check_hostname = False
        self.add_event_handler('session_start', self.iniciar)
        self.add_event_handler('message', self.recibir)
        self.add_event_handler('presence', self.presencia)

    async def iniciar(self, event):
        self.send_presence()
        await self.get_roster()
        self.ready.set()

    async def recibir(self, msg):
        self.xml.append(str(msg))
        if msg['body']:
            self.mensajes.put_nowait(msg)

    async def presencia(self, msg):
        self.xml.append(str(msg))
        self.presencias.put_nowait(msg)


async def esperar(cola, condicion):
    async def buscar():
        while True:
            item = await cola.get()
            if condicion(item):
                return item
    return await asyncio.wait_for(buscar(), 15)


async def main():
    a = Cliente('alumno', os.environ['CLAVEALUMNO'])
    b = Cliente('companero', os.environ['CLAVECOMPANERO'])
    resultado = {}
    try:
        for cliente in (a, b):
            cliente.connect((os.environ['SERVIDOR'], 5222))
        await asyncio.wait_for(asyncio.gather(a.ready.wait(), b.ready.wait()), 30)
        for origen, destino in ((a, b), (b, a)):
            await origen.update_roster(destino.boundjid.bare, name=destino.boundjid.user)
            origen.send_presence(pto=destino.boundjid.bare, ptype='subscribe')
            await esperar(destino.presencias, lambda p: p['type'] == 'subscribe')
            destino.send_presence(pto=origen.boundjid.bare, ptype='subscribed')
        await asyncio.sleep(1)
        roster = await a.get_roster()
        resultado['suscripcion'] = a.client_roster[b.boundjid.bare]['subscription']
        assert resultado['suscripcion'] == 'both'
        for show in ('', 'chat', 'away', 'xa', 'dnd'):
            a.send_presence(pshow=show, pstatus='Estoy en clase de prácticas')
            p = await esperar(b.presencias, lambda p: p['from'].bare == a.boundjid.bare and p['show'] == show and p['status'] == 'Estoy en clase de prácticas')
            resultado['presencia_' + (show or 'disponible')] = str(p)
        a.send_message(mto=b.boundjid.full, mbody='Hola, compañero', mtype='chat')
        recibido = await esperar(b.mensajes, lambda m: m['body'] == 'Hola, compañero')
        resultado['chat'] = str(recibido)
        mensaje = a.Message()
        mensaje['to'] = b.boundjid.full
        mensaje['type'] = 'chat'
        mensaje['body'] = 'Hola en negrita y cursiva'
        mensaje['html']['body'] = '<p xmlns="http://www.w3.org/1999/xhtml">Hola en <strong>negrita</strong> y <em>cursiva</em></p>'
        mensaje.send()
        recibido = await esperar(b.mensajes, lambda m: m['body'] == 'Hola en negrita y cursiva')
        assert 'http://jabber.org/protocol/xhtml-im' in str(recibido)
        resultado['xhtml'] = str(recibido)
        for estado in ('active', 'composing', 'paused', 'inactive'):
            mensaje = a.Message()
            mensaje['to'] = 'bot@ingserv00'
            mensaje['type'] = 'chat'
            mensaje['chat_state'] = estado
            mensaje.send()
            await asyncio.sleep(0.2)
        for texto, esperado in [('Hola', '¿Hola?'), ('=2**10', '1024'), ('=2+3*4', '14'), ('=1/0', 'Error en la expresión'), ('=__import__("os").environ', 'Error en la expresión')]:
            a.send_message(mto='bot@ingserv00', mbody=texto, mtype='chat')
            respuesta = await esperar(a.mensajes, lambda m: m['from'].bare == 'bot@ingserv00')
            assert respuesta['body'] == esperado, (texto, respuesta['body'])
            assert respuesta['chat_state'] == 'active'
            resultado[texto] = str(respuesta)
        Path('comprobacion.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    finally:
        await asyncio.gather(a.disconnect(), b.disconnect())


if __name__ == '__main__':
    asyncio.run(main())
