"""Regras do sistema: identidade temporária, fila, conversa e descarte.

Tudo fica SOMENTE na memória RAM. Nada é gravado em disco.
"""
import secrets
import threading
import time
import uuid
from collections import deque

from cryptography.fernet import Fernet

import moderacao

PAPEIS = ("estudante", "ouvinte")
TEMPO_INATIVO = 90          # segundos sem sinal até encerrar automaticamente
TAMANHO_MAXIMO = 1000


class Erro(Exception):
    def __init__(self, mensagem, codigo=400):
        super().__init__(mensagem)
        self.codigo = codigo


class Central:
    def __init__(self):
        self.trava = threading.RLock()
        self.usuarios = {}      # token secreto -> dados temporários
        self.conversas = {}     # id -> {"cifra", "tokens", "mensagens"}
        self.filas = {p: deque() for p in PAPEIS}
        self.avaliacoes = {"sim": 0, "nao": 0}   # só contagem, sem vínculo

    # ---------- identidade e pareamento ----------
    def entrar(self, papel):
        if papel not in PAPEIS:
            raise Erro("Papel inválido.")
        with self.trava:
            self.limpar_inativos()
            token = secrets.token_urlsafe(32)
            self.usuarios[token] = {
                "apelido": "anon-" + uuid.uuid4().hex[:6],
                "papel": papel, "estado": "aguardando",
                "conversa": None, "visto": time.time(), "avaliou": False,
            }
            self.filas[papel].append(token)
            self._parear()
            return token, self.usuarios[token]["apelido"]

    def _parear(self):
        est, ouv = self.filas["estudante"], self.filas["ouvinte"]
        while est and ouv:
            a, b = est.popleft(), ouv.popleft()   # quem esperou mais vai primeiro
            cid = uuid.uuid4().hex
            self.conversas[cid] = {"cifra": Fernet(Fernet.generate_key()),
                                   "tokens": (a, b), "mensagens": []}
            for t in (a, b):
                self.usuarios[t].update(estado="conversando", conversa=cid)

    def _usuario(self, token):
        u = self.usuarios.get(token)
        if not u:
            raise Erro("Sessão expirada.", 401)
        u["visto"] = time.time()
        return u

    # ---------- mensagens ----------
    def enviar(self, token, texto):
        texto = (texto or "").strip()
        if not texto:
            raise Erro("Mensagem vazia.")
        if len(texto) > TAMANHO_MAXIMO:
            raise Erro(f"Use no máximo {TAMANHO_MAXIMO} caracteres.")
        with self.trava:
            u = self._usuario(token)
            if u["estado"] != "conversando":
                raise Erro("Não há conversa ativa.", 409)
            abuso, risco = moderacao.analisar(texto)
            conversa = self.conversas[u["conversa"]]
            if risco:   # o alerta vale mesmo se a mensagem for bloqueada
                conversa["mensagens"].append({"tipo": "risco", "de": token, "dado": None})
            if not abuso:
                conversa["mensagens"].append({
                    "tipo": "texto", "de": token,
                    "dado": conversa["cifra"].encrypt(texto.encode()),  # cifrada em repouso
                })
            return {"enviada": not abuso, "risco": risco}

    def estado(self, token, desde=0):
        with self.trava:
            self.limpar_inativos()
            u = self._usuario(token)
            resposta = {"estado": u["estado"], "mensagens": [], "total": desde}
            if u["estado"] == "conversando":
                c = self.conversas[u["conversa"]]
                for m in c["mensagens"][max(desde, 0):]:
                    item = {"tipo": m["tipo"], "minha": m["de"] == token}
                    if m["tipo"] == "texto":
                        item["texto"] = c["cifra"].decrypt(m["dado"]).decode()
                    resposta["mensagens"].append(item)
                resposta["total"] = len(c["mensagens"])
            return resposta

    # ---------- encerramento ----------
    def encerrar(self, token):
        """Apaga o histórico e a chave. O outro lado é apenas avisado."""
        with self.trava:
            u = self._usuario(token)
            if u["estado"] == "aguardando":
                self.filas[u["papel"]].remove(token)
                u["estado"] = "encerrada"
            elif u["estado"] == "conversando":
                c = self.conversas.pop(u["conversa"])
                c["mensagens"].clear()
                c["cifra"] = None
                for t in c["tokens"]:
                    self.usuarios[t].update(estado="encerrada", conversa=None)

    def avaliar(self, token, ajudou):
        with self.trava:
            u = self._usuario(token)
            if u["estado"] != "encerrada" or u["papel"] != "estudante" or u["avaliou"]:
                raise Erro("Avaliação não disponível.", 409)
            u["avaliou"] = True
            self.avaliacoes["sim" if ajudou else "nao"] += 1

    def sair(self, token):
        """Encerra e esquece o identificador temporário."""
        with self.trava:
            if token in self.usuarios:
                self.encerrar(token)
                del self.usuarios[token]

    def limpar_inativos(self):
        with self.trava:
            limite = time.time() - TEMPO_INATIVO
            for token in [t for t, u in self.usuarios.items() if u["visto"] < limite]:
                self.sair(token)

    def resumo(self):
        with self.trava:
            return {"ouvintes": len(self.filas["ouvinte"]),
                    "estudantes": len(self.filas["estudante"]),
                    "avaliacoes": dict(self.avaliacoes)}
