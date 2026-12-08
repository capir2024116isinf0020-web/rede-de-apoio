"""Moderação automática: bloqueio de abuso e alerta de risco (regex)."""
import re
import unicodedata

# Ofensas, xingamentos e discurso de ódio (sem acentos, em minúsculas).
# Edite esta lista para ajustar o filtro.
ABUSO = [
    # Palavrões e xingamentos
    "merda", "bosta", "porra", "caralho", "puta", "putinha",
    "fdp", "vsf", "vtnc", "filho da puta", "foda-se",
    "foder", "se fode", "vai se foder", "cu", "cuzao",
    "arrombado", "arrombada", "desgracado", "desgracada",

    # Ofensas pessoais
    "babaca", "otario", "otaria", "idiota", "imbecil",
    "burro", "burra", "lixo humano", "retardado",
    "retardada", "mongol", "mongoloide", "inutil",
    "fracassado", "fracassada", "nojento", "nojenta",
    "ridiculo", "ridicula", "patetico", "patetica",
    "verme", "animal", "desprezivel", "asqueroso",
    "asquerosa", "escroto", "escrota", "macaco", "macaca", "mono",
    "filho da tres peito", "filho da minha janta", "filho da gostosa", 

    # Humilhações e provocações
    "vai se fuder",
    "ninguem gosta de voce",
    "voce nao presta",
    "voce e um lixo",
    "voce e horrivel",
    "voce e ridiculo",
    "todo mundo te odeia",
    "ninguem te suporta",
    "cala a boca",
    "vai embora",
    "some daqui",
    "nao serve pra nada",
    "voce nao vale nada",
    "seu fracassado",
    "sua fracassada",
    "perdedor",
    "perdedora",

    # Intimidação e ameaças
    "vou acabar com voce",
    "vou te pegar",
    "vou te destruir",
    "voce vai pagar",
    "quero te ver sofrer",
    "vou fazer voce sofrer",
    "te odeio",
    "odeio voce",
    "vou acabar com sua vida",

    # Abreviações e gírias
    "pqp", "krl", "vsfd", "tnc", "fml",
    "crl", "fdp", "pnc", "tmnc", "arromb",

    # Expressões ofensivas
    "se mata",
    "vai tomar no cu",
    "vai pro inferno",
    "vai a merda",
    "vai se lascar",
    "seu lixo",
    "sua lixo",
    "seu idiota",
    "sua idiota",
    "seu imbecil",
    "sua imbecil"
]

# Expressões que indicam crise grave ou risco à integridade (própria ou de outros).
RISCO = [
    r"suicid\w*",
    r"(me|se) mat(ar|o|ando|arei)",
    r"vou me matar",
    r"(quero|queria|vontade de|penso em|pensando em|prefiro) (morrer|sumir para sempre|sumir pra sempre|desaparecer)",
    r"(tirar|acabar com)( a)? (minha|propria) vida",
    r"(nao|n) (quero|aguento|consigo) mais viver",
    r"(nao|n) vale (a pena )?viver",
    r"(me cortar|me corto|me cortando|me machucar|me machuco|me machucando|me ferir|automutil\w*)",
    r"me enforc\w*",
    r"overdose",
    r"(tomar|tomei) (um monte de|varios|muitos|todos os) (remedios|comprimidos)",
    r"(melhor|seria melhor) (sem mim|se eu morresse|eu morrer)",
    r"(vou|quero) (matar|atirar em|esfaquear) \w+",
    r"(estou sendo|fui|sendo) (abusad[oa]|estuprad[oa]|agredid[oa]|espancad[oa])",
    r"(me|nos) (bate|batem|espanca|agride|abusa)",
]

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s",
                       "7": "t", "@": "a", "$": "s"})


def normalizar(texto):
    """Remove acentos, disfarces (m3rd@, p.o.r.r.a) e pontuação."""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    # troca números/símbolos por letras só em "palavras" que já têm letras
    t = re.sub(r"\S+", lambda m: m[0].translate(_LEET) if re.search("[a-z]", m[0]) else m[0], t)
    # junta letras soletradas: "m e r d a" / "m.e.r.d.a"
    t = re.sub(r"\b(?:[a-z][\s.\-_*]+){2,}[a-z]\b", lambda m: re.sub(r"[^a-z]", "", m[0]), t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


def _flexivel(frase):
    """Aceita letras repetidas (meeerda) e plural."""
    palavras = ["".join(c + "+" for c in p) for p in frase.split()]
    return r"\s+".join(palavras) + "s*"


_RE_ABUSO = re.compile(r"\b(?:" + "|".join(_flexivel(p) for p in ABUSO) + r")\b")
_RE_RISCO = re.compile(r"\b(?:" + "|".join(RISCO) + r")\b")


def analisar(texto):
    """Retorna (tem_abuso, tem_risco). As duas checagens são independentes."""
    t = normalizar(texto)
    # reduz letras repetidas: "morrrrer" -> "morrer", "queeero" -> "quero"
    curto = re.sub(r"([rs])\1{2,}", r"\1\1", t)
    curto = re.sub(r"([a-qt-z])\1+", r"\1", curto)
    risco = bool(_RE_RISCO.search(t) or _RE_RISCO.search(curto))
    return bool(_RE_ABUSO.search(t)), risco
