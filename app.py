"""Abrigo - rede anônima de apoio emocional. Execute: python app.py"""
import logging
import os
import threading
import time

from flask import Flask, jsonify, render_template, request

from nucleo import Central, Erro

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
central = Central()


def corpo():
    dados = request.get_json(silent=True, force=True)
    return dados if isinstance(dados, dict) else {}


def token():
    # no corpo do POST: não aparece em URL nem em histórico
    return str(corpo().get("token", ""))


@app.errorhandler(Erro)
def tratar(e):
    return jsonify(erro=str(e)), e.codigo


@app.after_request
def cabecalhos(r):
    r.headers["Cache-Control"] = "no-store"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = "default-src 'self'"
    return r


@app.get("/")
def inicio():
    return render_template("index.html")


@app.get("/api/resumo")
def resumo():
    central.limpar_inativos()
    return jsonify(central.resumo())


@app.post("/api/entrar")
def entrar():
    t, apelido = central.entrar(corpo().get("papel"))
    return jsonify(token=t, apelido=apelido)


@app.post("/api/estado")
def estado():
    desde = corpo().get("desde", 0)
    return jsonify(central.estado(token(), desde if isinstance(desde, int) else 0))


@app.post("/api/enviar")
def enviar():
    texto = corpo().get("texto", "")
    return jsonify(central.enviar(token(), texto if isinstance(texto, str) else ""))


@app.post("/api/encerrar")
def encerrar():
    central.encerrar(token())
    return jsonify(ok=True)


@app.post("/api/avaliar")
def avaliar():
    central.avaliar(token(), corpo().get("ajudou") is True)
    return jsonify(ok=True)


@app.post("/api/sair")
def sair():
    central.sair(token())
    return jsonify(ok=True)


def faxina():
    while True:
        time.sleep(15)
        central.limpar_inativos()


if __name__ == "__main__":
    # sem log de acessos: o endereço IP de ninguém é registrado
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    threading.Thread(target=faxina, daemon=True).start()
    host = os.environ.get("HOST", "127.0.0.1")
    porta = int(os.environ.get("PORT", "5000"))
    print(f"Abrigo no ar: http://127.0.0.1:{porta}  (Ctrl+C para parar)")
    app.run(host=host, port=porta, threaded=True, debug=False)
