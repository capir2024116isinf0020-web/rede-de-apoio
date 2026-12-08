# Abrigo — Rede Anônima de Apoio Emocional para Estudantes
MVP em Python (Flask) · Hackathon IFPI Campus Piripiri

## Como executar
Precisa de Python 3.10+. Dentro desta pasta:

    pip install -r requirements.txt
    python app.py

Abra http://127.0.0.1:5000 em **duas abas** (ou uma normal e uma anônima):
uma como Estudante, outra como Ouvinte.

Testes: `python -m unittest discover tests`

Para usar em vários computadores/celulares da mesma rede (só para demonstração):
- Windows (PowerShell): `$env:HOST="0.0.0.0"; python app.py`
- Linux/Mac: `HOST=0.0.0.0 python app.py`

e acesse `http://IP-DO-SEU-PC:5000`.

## Requisitos atendidos
| Requisito | Onde |
|---|---|
| 3.1 Anonimato: sem dados pessoais, ID com `uuid` | `nucleo.py` → `entrar` |
| 3.2 Interface web, papéis, envio e recebimento | `app.py`, `templates/`, `static/` |
| 3.3 Bloqueio de abuso e alerta CVV 188 | `moderacao.py` |
| 3.4 Só memória RAM, apagado ao encerrar | `nucleo.py` → `encerrar` |
| Diferencial: fila de pareamento | `nucleo.py` → `_parear` |
| Diferencial: criptografia em repouso (Fernet) | `nucleo.py` → `enviar` |
| Diferencial: avaliação anônima | `nucleo.py` → `avaliar` |

## Roteiro de apresentação (3 min)
1. Abrir duas abas e mostrar o pareamento automático e os IDs `anon-xxxxxx`.
2. Trocar mensagens normais.
3. Enviar um xingamento disfarçado (`m3rd@`): é bloqueado.
4. Enviar uma frase de risco (avise antes que é uma simulação): aparece o CVV.
5. Encerrar: o histórico some das duas telas e do servidor. Avaliar.

## Decisões de projeto
- Mensagem de risco **não é silenciada** (a menos que também tenha ofensa): o pedido de ajuda chega ao ouvinte, e os dois recebem orientação.
- Sem cookies, sem banco de dados e sem log de acessos.
- Fechar a aba, ou ficar 90 s sem sinal, encerra e apaga a conversa.

## Limitações (diga isso à banca)
- Filtro por lista não entende contexto: pode deixar passar algo ou bloquear sem necessidade.
- A criptografia é **em repouso**, não ponta a ponta: o servidor consegue ler. Em trânsito exigiria HTTPS.
- O anonimato é no aplicativo; a rede da escola ainda enxerga endereços IP.
- Uso real exigiria supervisão de adultos/psicólogo, treinamento de ouvintes, denúncia, HTTPS e análise da LGPD (há menores envolvidos).
