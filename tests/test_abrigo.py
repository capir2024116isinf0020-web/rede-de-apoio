import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moderacao import analisar
from nucleo import Central, Erro


class Moderacao(unittest.TestCase):
    def test_abuso(self):
        for t in ["seu idiota", "que M3RD@", "p.o.r.r.a", "meeerda", "vai se foder"]:
            self.assertTrue(analisar(t)[0], t)

    def test_risco(self):
        for t in ["quero morrer", "penso em suicídio", "vou me matar", "NÃO AGUENTO MAIS VIVER",
                  "tenho me cortado e me machucado, quero me cortar", "qu3ro morrrrer"]:
            self.assertTrue(analisar(t)[1], t)

    def test_frases_normais(self):
        for t in ["estou ansioso com a prova", "tirei 188 pontos", "o computador travou",
                  "minha matemática está difícil", "quero muito passar"]:
            self.assertEqual(analisar(t), (False, False), t)


class Fluxo(unittest.TestCase):
    def setUp(self):
        self.c = Central()
        self.e, _ = self.c.entrar("estudante")
        self.o, _ = self.c.entrar("ouvinte")

    def test_envio_cifrado_e_apagado(self):
        self.c.enviar(self.e, "oi, tudo difícil")
        conversa = next(iter(self.c.conversas.values()))
        self.assertNotIn(b"oi, tudo", conversa["mensagens"][0]["dado"])
        self.assertEqual(self.c.estado(self.o)["mensagens"][0]["texto"], "oi, tudo difícil")
        self.c.encerrar(self.o)
        self.assertEqual(self.c.conversas, {})
        self.assertEqual(conversa["mensagens"], [])
        self.assertEqual(self.c.estado(self.e)["estado"], "encerrada")

    def test_bloqueio_e_alerta(self):
        r = self.c.enviar(self.e, "sou um idiota, quero morrer")
        self.assertEqual(r, {"enviada": False, "risco": True})
        self.assertEqual([m["tipo"] for m in self.c.estado(self.o)["mensagens"]], ["risco"])

    def test_avaliacao_uma_vez(self):
        self.c.encerrar(self.e)
        self.c.avaliar(self.e, True)
        with self.assertRaises(Erro):
            self.c.avaliar(self.e, True)

    def test_inativo_e_removido(self):
        self.c.usuarios[self.e]["visto"] = 0
        self.c.limpar_inativos()
        self.assertEqual(self.c.conversas, {})
        self.assertNotIn(self.e, self.c.usuarios)


if __name__ == "__main__":
    unittest.main()
