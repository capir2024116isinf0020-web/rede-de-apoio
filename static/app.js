// O token fica só na memória da aba: sem cookies e sem localStorage.
const $ = (s) => document.querySelector(s);
let token = null, papel = null, total = 0, relogio = null, anterior = null;

async function api(rota, dados = {}) {
  const r = await fetch("/api/" + rota, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, ...dados }),
  });
  const json = await r.json();
  if (!r.ok) throw Object.assign(new Error(json.erro), { codigo: r.status });
  return json;
}

function mostrar(nome) {
  document.querySelectorAll(".tela").forEach((t) => (t.hidden = t.id !== "tela-" + nome));
}

function balao(classe, texto) {
  const div = document.createElement("div");
  div.className = "msg " + classe;
  div.textContent = texto; // textContent impede injeção de HTML
  $("#mensagens").append(div);
  $("#mensagens").scrollTop = $("#mensagens").scrollHeight;
}

function aviso(texto) {
  $("#aviso").textContent = texto;
  $("#aviso").hidden = !texto;
}

function alertaRisco(minha) {
  $("#alerta-texto").textContent = minha
    ? "O que você escreveu mostra que pode estar vivendo um momento muito difícil. Há pessoas preparadas para ajudar agora."
    : "A pessoa com quem você conversa pode estar em risco. Não carregue isso sozinho(a): passe o contato abaixo e avise um adulto de confiança ou a equipe da escola.";
  if (!$("#alerta").open) $("#alerta").showModal();
  balao("sistema", "CVV: ligue 188 (grátis, 24h) ou acesse cvv.org.br. Em perigo imediato, ligue 192.");
}

async function entrar(escolha) {
  try {
    token = null;
    const r = await api("entrar", { papel: escolha });
    token = r.token; papel = escolha; total = 0; anterior = "aguardando";
    document.querySelectorAll(".apelido").forEach((e) => (e.textContent = r.apelido));
    $("#espera-titulo").textContent = papel === "estudante" ? "Procurando um ouvinte…" : "Aguardando um estudante…";
    $("#mensagens").replaceChildren();
    $("#texto").value = "";
    aviso("");
    mostrar("espera");
    atualizar();
  } catch (e) { alert("Não foi possível entrar. O servidor está ligado?"); }
}

// consulta o servidor a cada 1,2 s (uma consulta por vez, sem duplicar)
async function atualizar() {
  clearTimeout(relogio);
  const meu = token;
  if (!meu) return;
  try {
    const r = await api("estado", { desde: total });
    if (meu !== token) return;
    if (r.estado === "conversando") {
      if (anterior !== "conversando") {
        mostrar("chat");
        $("#titulo-chat").textContent = papel === "estudante" ? "Um ouvinte está com você" : "Um estudante precisa de você";
        balao("sistema", papel === "estudante"
          ? "Conexão feita. Conte o que quiser, no seu tempo. Não compartilhe dados pessoais."
          : "Escute sem julgar, não prometa segredo sobre riscos e não peça dados pessoais.");
      }
      for (const m of r.mensagens) {
        if (m.tipo === "risco") alertaRisco(m.minha);
        else balao(m.minha ? "minha" : "outra", m.texto);
      }
      total = r.total;
    } else if (r.estado === "encerrada") {
      return fim();
    }
    anterior = r.estado;
  } catch (e) {
    if (e.codigo === 401) return inicio();
    aviso("Sem conexão com o servidor. Tentando novamente…");
  }
  if (meu === token) relogio = setTimeout(atualizar, 1200);
}

function fim() {
  clearTimeout(relogio);
  $("#mensagens").replaceChildren(); // apaga também da tela
  $("#texto").value = "";
  $("#alerta").close();
  $("#avaliacao").hidden = papel !== "estudante";
  $("#obrigado").hidden = papel === "estudante";
  $("#obrigado").textContent = "Obrigado por ouvir um colega. Cuide de você também. 💜";
  mostrar("fim");
}

function inicio() {
  clearTimeout(relogio);
  if (token) api("sair").catch(() => {});
  token = null;
  $("#mensagens").replaceChildren();
  mostrar("inicio");
  resumo();
}

async function resumo() {
  if (token) return;
  try {
    const r = await (await fetch("/api/resumo")).json();
    const a = r.avaliacoes, n = a.sim + a.nao;
    $("#resumo").textContent =
      `Na fila agora: ${r.ouvintes} ouvinte(s) · ${r.estudantes} estudante(s)` +
      (n ? ` · ${a.sim} de ${n} avaliações disseram que ajudou` : "");
  } catch (e) {}
}

document.querySelectorAll("[data-papel]").forEach((b) => (b.onclick = () => entrar(b.dataset.papel)));
$("#cancelar").onclick = inicio;
$("#voltar").onclick = inicio;
$("#fechar-alerta").onclick = () => $("#alerta").close();

$("#encerrar").onclick = async () => {
  if (!confirm("Encerrar a conversa? O histórico será apagado para os dois.")) return;
  try { await api("encerrar"); fim(); } catch (e) { aviso(e.message); }
};

$("#formulario").onsubmit = async (ev) => {
  ev.preventDefault();
  const texto = $("#texto").value.trim();
  if (!texto) return;
  try {
    const r = await api("enviar", { texto });
    if (r.enviada) { $("#texto").value = ""; aviso(""); }
    else aviso("Mensagem bloqueada: ofensas e xingamentos não são permitidos. Tente dizer de outro jeito.");
    atualizar();
  } catch (e) { aviso(e.message); }
};

$("#texto").onkeydown = (ev) => {
  if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); $("#formulario").requestSubmit(); }
};

document.querySelectorAll("[data-ajudou]").forEach((b) => (b.onclick = async () => {
  try {
    await api("avaliar", { ajudou: b.dataset.ajudou === "sim" });
    $("#avaliacao").hidden = true;
    $("#obrigado").textContent = "Obrigado! Sua avaliação foi registrada de forma anônima.";
    $("#obrigado").hidden = false;
  } catch (e) {}
}));

// fechar a aba encerra e apaga a conversa
window.addEventListener("pagehide", () => {
  if (token) navigator.sendBeacon("/api/sair", JSON.stringify({ token }));
});
window.addEventListener("pageshow", (e) => { if (e.persisted) location.reload(); });

resumo();
setInterval(resumo, 5000);
