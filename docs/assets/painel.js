/* Painel de internações em Botucatu/SP (SIH/SUS, 2015–2025).
   Lê dados.json (gerado por painel/gerar_dados_html.py) e só desenha e soma: as estatísticas vêm
   prontas do Python. Somas e médias de período ficam em calculos.js, testado contra o Python. */
(function () {
'use strict';

// ── Constantes ──────────────────────────────────────────────────────────────
const ESTACOES = ['Verão', 'Outono', 'Inverno', 'Primavera'];
const ESTACAO_DATAS = ['21/12 a 19/03', '20/03 a 20/06', '21/06 a 21/09', '22/09 a 20/12'];
const ESTACOES_L = ['verão', 'outono', 'inverno', 'primavera'];
const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
const MESES_L = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
const SEMANA = ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado'];
const ORDEM = ['resp', 'cardio', 'diarreicas'];
const NOME = {resp: 'Respiratórias', cardio: 'Cardiovasculares', diarreicas: 'Diarreicas'};
const CID = {resp: 'J00–J99', cardio: 'I00–I99', diarreicas: 'A00–A09'};
const SIMBOLO = {resp: 'circle', cardio: 'rect', diarreicas: 'triangle'};
const GLIFO = {resp: '●', cardio: '■', diarreicas: '▲'};
const SECOES = ['visao-geral', 'calendario', 'sazonalidade', 'tendencias', 'ondas-calor', 'dados'];
const REPO = 'https://github.com/guilhermedopp/datasus-botucatu-pibic';
const RAMPA = {
  claro: {resp: ['#dbe7fd', '#9dbdf6', '#5a8ef0', '#1f55c8', '#123582'],
          cardio: ['#fbe4d7', '#f4b08a', '#e2723c', '#b4440f', '#702707'],
          diarreicas: ['#d3f0ea', '#8fd5c7', '#3aa597', '#0f766e', '#0a4842']},
  escuro: {resp: ['#1a2b4d', '#1f4c8f', '#2f74d0', '#6aa6f2', '#c4ddfc'],
           cardio: ['#3a2216', '#7a3a19', '#c2561f', '#ee8c54', '#fad0b2'],
           diarreicas: ['#0e2e2a', '#115a50', '#0b8c78', '#3cc4a8', '#aef0e2']}
};
const MOV = {
  reduzido: () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches,
  inicial: 500, atualiza: 280, curva: 'cubicOut', detalhe: 180
};
// Animação pontual de um bloco que acabou de mudar (Web Animations API). O valor novo já está na tela.
function realcar(el, dx) {
  if (!el || carregando || MOV.reduzido() || typeof el.animate !== 'function') return;
  if (el.getAnimations) el.getAnimations().forEach(a => a.cancel());
  el.animate([{opacity: 0.5, transform: dx ? `translateX(${dx}px)` : 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: MOV.detalhe, easing: 'ease-out'});
}
const rolagem = () => MOV.reduzido() ? 'auto' : 'smooth';

// ── Utilitários ─────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);
const nf = new Intl.NumberFormat('pt-BR');
const dec = (x, c = 1) => (x == null || isNaN(x)) ? '–' : Number(x).toLocaleString('pt-BR', {minimumFractionDigits: c, maximumFractionDigits: c}).replace(/^-/, '−');
const fp = p => p == null ? '–' : p < 0.001 ? '< 0,001' : dec(p, 3);
const sinal = x => (x > 0 ? '+' : x < 0 ? '−' : '') + dec(Math.abs(x));
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const dataBR = iso => iso.split('-').reverse().join('/');
const dataLonga = iso => { const [a, m, d] = iso.split('-'); return `${+d} de ${MESES_L[+m - 1]} de ${a}`; };
const marcaSVG = (g, cor) => {
  const f = {circle: '<circle cx="6" cy="6" r="5"/>', rect: '<rect x="1.5" y="1.5" width="9" height="9" rx="1"/>', triangle: '<path d="M6 1l5.2 9.5H.8z"/>'}[SIMBOLO[g]];
  return `<span class="marca" aria-hidden="true"><svg viewBox="0 0 12 12" fill="${cor || `var(--${g})`}">${f}</svg></span>`;
};
const ICONES = {
  zoom: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2.5 8a5.5 5.5 0 109.4-3.9M12 1.5v3h-3"/></svg>',
  amplia: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M9.5 2.5h4v4M6.5 13.5h-4v-4M13.5 2.5L9 7M2.5 13.5L7 9"/></svg>',
  png: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M8 2v8M4.5 6.5L8 10l3.5-3.5M2.5 13.5h11"/></svg>'
};
let avisoT;
function anunciar(msg) { const a = $('anuncio'); a.textContent = ''; clearTimeout(avisoT); avisoT = setTimeout(() => { a.textContent = msg; }, 60); }

// ── Estado ──────────────────────────────────────────────────────────────────
const S = {aba: 'visao-geral', grupos: new Set(ORDEM), ini: 0, fim: 0, semCovid: false,
           ano: 0, dia: null, elevados: false, gMapa: 'resp', nivel: 'mes', escala: 'propria', tema: 'auto',
           zoom: null, anoCalor: 0, expo: 'onda', onda: null, estacao: null, reta: true};
let D = null, datas = [], graficos = {}, carregando = true;

const sel = () => ORDEM.filter(g => S.grupos.has(g));
const SR = () => D.series.corrigida;
const cenario = () => S.semCovid ? 'sem_2020_2021' : 'completa';
const est = () => SR().estatisticas[cenario()];
const anoMin = () => D.anos[0], anoMax = () => D.anos[D.anos.length - 1];
const excluidos = () => S.semCovid ? [2020, 2021] : [];
const rotPeriodo = () => `${S.ini}–${S.fim}${S.semCovid && S.ini <= 2021 && S.fim >= 2020 ? ' sem 2020–2021' : ''}`;
const rotCenario = () => `${anoMin()}–${anoMax()}${S.semCovid ? ' sem 2020–2021' : ''}`;
const anoDe = i => +datas[i].slice(0, 4);

// ── Tema e cores ────────────────────────────────────────────────────────────
function escuro() { return document.documentElement.dataset.tema === 'escuro'; }
function cores() {
  const cs = getComputedStyle(document.documentElement), v = n => cs.getPropertyValue(n).trim();
  return {resp: v('--resp'), cardio: v('--cardio'), diarreicas: v('--diarreicas'), texto: v('--texto'), texto2: v('--texto-2'),
          linha: v('--linha'), forte: v('--linha-forte'), cartao: v('--cartao'), fundo: v('--fundo'), fundo2: v('--fundo-2'),
          destaque: v('--destaque'), zero: escuro() ? '#1f2233' : '#eceff4'};
}
const rampa = g => RAMPA[escuro() ? 'escuro' : 'claro'][g];
function aplicarTema(t, salvar) {
  S.tema = t;
  const esc_ = t === 'escuro' || (t === 'auto' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.tema = esc_ ? 'escuro' : 'claro';
  document.querySelectorAll('button[data-tema]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tema === t));
  if (salvar) { try { t === 'auto' ? localStorage.removeItem('tema') : localStorage.setItem('tema', t); } catch (e) { /* sem armazenamento */ } }
}

// ── ECharts: configuração reutilizável ──────────────────────────────────────
function animacao() {
  if (MOV.reduzido()) return {animation: false};
  return {animation: true, animationDuration: carregando ? MOV.inicial : MOV.atualiza, animationEasing: MOV.curva,
          animationDurationUpdate: MOV.atualiza, animationEasingUpdate: MOV.curva};
}
function base() {
  const c = cores();
  return Object.assign({
    textStyle: {fontFamily: 'Inter, system-ui, sans-serif', color: c.texto2, fontSize: 12},
    tooltip: {backgroundColor: c.cartao, borderColor: c.linha, borderWidth: 1, padding: [8, 10], confine: true,
              textStyle: {color: c.texto, fontSize: 12.5}, extraCssText: `box-shadow:0 6px 18px rgba(0,0,0,.14);border-radius:8px;transition:opacity 120ms ease, transform 120ms ease;`,
              transitionDuration: MOV.reduzido() ? 0 : 0.12}
  }, animacao());
}
const eixoY = (c, extra) => Object.assign({type: 'value', splitLine: {lineStyle: {color: c.linha}}, axisLabel: {color: c.texto2, formatter: v => nf.format(v)}}, extra || {});
const eixoX = (c, extra) => Object.assign({axisLine: {lineStyle: {color: c.forte}}, axisTick: {show: false}, axisLabel: {color: c.texto2}}, extra || {});
function grafico(id) {
  const el = $(id);
  if (!el) return null;
  if (graficos[id] && graficos[id].getDom() !== el) { graficos[id].dispose(); delete graficos[id]; }
  if (!graficos[id]) graficos[id] = echarts.init(el, null, {renderer: 'svg'});
  return graficos[id];
}
// Atualiza sem recriar o gráfico: cada série tem id estável, então o ECharts anima só o que mudou.
// Séries que saíram da opção são removidas; o resto é mesclado.
function aplicar(ch, opt) {
  opt.series.forEach((s, k) => { if (s.id == null) s.id = s.name || 's' + k; });
  ch.setOption(opt, {replaceMerge: ['series']});
}
function descrever(id, texto) { const el = $(id); if (el) el.setAttribute('aria-label', texto); }
function redimensionar() { Object.values(graficos).forEach(c => { if (!c.isDisposed() && c.getDom().offsetParent !== null) c.resize(); }); }

// Cartão com gráfico e ações (ampliar, exportar, restaurar zoom)
function cartaoGrafico(id, titulo, h3, acoes, classe, extra) {
  return `<div class="cartao" data-grafico="${id}" data-titulo="${esc(titulo)}">
    <div class="cartao-topo"><h3>${h3}</h3><div class="cartao-acoes" data-acoes="${acoes}"></div></div>
    <div class="graf ${classe || ''}" id="${id}" role="img"></div>${extra || ''}</div>`;
}
function montarAcoes(raiz) {
  (raiz || document).querySelectorAll('.cartao-acoes[data-acoes]:not([data-ok])').forEach(div => {
    const id = div.closest('[data-grafico]').dataset.grafico, a = div.dataset.acoes.split(' ');
    div.innerHTML = (a.includes('zoom') ? `<button type="button" class="btn icone peq" data-acao="zoom" data-alvo="${id}" title="Restaurar zoom" aria-label="Restaurar zoom">${ICONES.zoom}</button>` : '') +
      (a.includes('amplia') ? `<button type="button" class="btn icone peq" data-acao="amplia" data-alvo="${id}" title="Ampliar" aria-label="Ampliar gráfico">${ICONES.amplia}</button>` : '') +
      (a.includes('exporta') ? `<button type="button" class="btn peq" data-acao="png" data-alvo="${id}" title="Baixar imagem PNG">${ICONES.png}PNG</button><button type="button" class="btn peq" data-acao="svg" data-alvo="${id}" title="Baixar imagem SVG">SVG</button>` : '');
    div.dataset.ok = 1;
  });
}

// Exportação com título, fonte, período e versão
function legendaExport(id) {
  if (/calor|^df-/.test(id || '')) {
    const e = (D.calor && D.calor.estacao) || {};
    return `Internações: SIH/SUS (DATASUS), série corrigida, ${anoMin()}–${anoMax()} · temperatura: INMET, estação ${e.codigo || ''} · dados ${D.versao_dados} · ${REPO.replace('https://', '')}`;
  }
  return `Fonte: SIH/SUS (DATASUS), residentes de Botucatu/SP · ${rotPeriodo()} · dados ${D.versao_dados} · ${REPO.replace('https://', '')}`;
}
function opcaoParaExportar(id) {
  const c = graficos[id];
  const opt = c.getOption();
  const card = document.querySelector(`[data-grafico="${id}"]`);
  const titulo = (card && card.dataset.titulo) || '';
  const cc = cores();
  const desloca = (lista, campo, d) => (lista || []).forEach(x => { if (x && typeof x[campo] === 'number') x[campo] += d; });
  desloca(opt.grid, 'top', 46); desloca(opt.grid, 'bottom', 26); desloca(opt.calendar, 'top', 46); desloca(opt.legend, 'top', 46);
  desloca(opt.visualMap, 'top', 46);
  (opt.visualMap || []).forEach(v => { if (typeof v.bottom === 'number') v.bottom += 26; });
  opt.title = [{text: titulo, left: 16, top: 12, textStyle: {fontFamily: 'Inter, sans-serif', fontSize: 16, fontWeight: 600, color: cc.texto}}];
  opt.graphic = [{type: 'text', left: 16, bottom: 8, style: {text: legendaExport(id === 'g-ampliado' ? ampliadoDe : id), fill: cc.texto2, font: '11px Inter, sans-serif'}}];
  opt.series = (opt.series || []).filter(Boolean);
  opt.animation = false;
  opt.backgroundColor = cc.cartao;
  (opt.dataZoom || []).forEach(z => { if (z.type === 'slider') z.show = false; });
  return opt;
}
function exportar(id, tipo) {
  if (!graficos[id]) return;
  const src = graficos[id].getDom();
  const w = Math.max(900, src.clientWidth || 900), h = Math.max(480, (src.clientHeight || 400) + 72);
  const div = document.createElement('div');
  div.style.cssText = `position:fixed;left:-10000px;top:0;width:${w}px;height:${h}px`;
  document.body.appendChild(div);
  const tmp = echarts.init(div, null, {renderer: tipo === 'png' ? 'canvas' : 'svg', width: w, height: h});
  try {
    tmp.setOption(opcaoParaExportar(id));
    const url = tmp.getDataURL({type: tipo, pixelRatio: 2, backgroundColor: cores().cartao});
    const a = document.createElement('a');
    a.href = url;
    a.download = `botucatu_${id.replace(/^g-/, '')}_${S.ini}-${S.fim}.${tipo}`;
    document.body.appendChild(a); a.click(); a.remove();
    anunciar(`Imagem ${tipo.toUpperCase()} gerada.`);
  } finally { tmp.dispose(); div.remove(); }
}

// Ampliação em tela cheia (diálogo)
let origemFoco = null, ampliadoDe = null;
function ampliar(id, botao) {
  if (!graficos[id]) return;
  const dlg = $('ampliar');
  origemFoco = botao || document.activeElement;
  ampliadoDe = id;
  const card = document.querySelector(`[data-grafico="${id}"]`);
  $('ampliar-titulo').textContent = (card && card.dataset.titulo) || '';
  const temZoom = (graficos[id].getOption().dataZoom || []).length > 0;
  $('ampliar-acoes').innerHTML = (temZoom ? `<button type="button" class="btn icone peq" data-acao="zoom" data-alvo="g-ampliado" aria-label="Restaurar zoom" title="Restaurar zoom">${ICONES.zoom}</button>` : '') +
    `<button type="button" class="btn peq" data-acao="png" data-alvo="g-ampliado">${ICONES.png}PNG</button><button type="button" class="btn peq" data-acao="svg" data-alvo="g-ampliado">SVG</button>`;
  if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', '');
  requestAnimationFrame(() => {
    const c = grafico('g-ampliado');
    const opt = graficos[id].getOption();
    opt.series = (opt.series || []).filter(Boolean);
    opt.animation = false;
    c.setOption(opt, true);
    c.resize();
    const dom = $(id); descrever('g-ampliado', dom.getAttribute('aria-label') || '');
    const cardAmpl = document.querySelector('dialog [data-grafico]');
    if (!cardAmpl) dlg.querySelector('.ampliar-corpo').dataset.grafico = 'g-ampliado';
    dlg.querySelector('.ampliar-corpo').dataset.titulo = $('ampliar-titulo').textContent;
    $('ampliar-fechar').focus();
  });
}
function fecharAmpliado() {
  if (graficos['g-ampliado']) { graficos['g-ampliado'].dispose(); delete graficos['g-ampliado']; }
  ampliadoDe = null;
  if (origemFoco && document.contains(origemFoco)) origemFoco.focus();
}

// ── Cabeçalho ───────────────────────────────────────────────────────────────
function cabecalho() {
  const [ua, um] = D.ultima_competencia.split('-');
  const ultComp = `${MESES[+um - 1].toLowerCase()}/${ua}`;
  $('meta').innerHTML = [
    `Período <b>${dataBR(D.inicio)} a ${dataBR(D.fim)}</b>`,
    `Fonte <b>SIH/SUS (DATASUS)</b>`,
    `Dados <b>${esc(D.versao_dados)}</b>`,
    `Coleta <b>${dataBR(D.data_coleta)}</b> (arquivos até ${ultComp})`
  ].map(t => `<li>${t}</li>`).join('');
  const c = D.series.corrigida.diario.resp;
  const antes = Calc.mediaAnual(c, datas, 2015, 2019), depois = Calc.mediaAnual(c, datas, 2022, 2025);
  const pct = Math.round((depois / antes - 1) * 100);
  $('resultado').innerHTML = `<span class="rot">Resultado descritivo</span><p>As internações respiratórias passaram de uma média de
    <b class="num">${nf.format(Math.round(antes))}</b> por ano em 2015–2019 para <b class="num">${nf.format(Math.round(depois))}</b> por ano em 2022–2025
    (${pct > 0 ? '+' : ''}${pct}%). É uma comparação entre períodos: não indica a causa nem desconta mudanças na população ou na rede de atendimento.
    As cardiovasculares mudaram menos e as diarreicas são raras.</p>`;
  const u = anoMax();
  document.querySelectorAll('.v-dados').forEach(e => { e.textContent = D.versao_dados; });
  document.querySelectorAll('.ult-comp').forEach(e => { e.textContent = ultComp; });
  document.querySelectorAll('.ultimo-ano').forEach(e => { e.textContent = u; });
  document.querySelectorAll('.janela-ult').forEach(e => { e.textContent = D.cobertura_janela[u]; });
  document.querySelectorAll('.n-rd').forEach(e => { e.textContent = D.arquivos_rd; });
  $('citacao').textContent = `Pinto GOP. Internações hospitalares em Botucatu/SP (SIH/SUS, 2015–2025): pipeline aberto de dados e painel [software e dados]. Versão de dados ${D.versao_dados}. PIBIC/CNPq, INPE; 2026. Disponível em: ${REPO}`;
  $('rodape').textContent = `Projeto PIBIC/CNPq (INPE). Fonte: SIH/SUS (DATASUS). Dados ${D.versao_dados}, coleta em ${dataBR(D.data_coleta)}.`;
}

// ── Filtros ─────────────────────────────────────────────────────────────────
const ATALHOS = [['Série completa', null, null], ['2015–2019', 2015, 2019], ['2020–2021', 2020, 2021], ['2022–2025', 2022, 2025]];
function filtros() {
  const c = cores();
  $('f-grupos').innerHTML = ORDEM.map(g => `<button type="button" class="btn chip" data-g="${g}" aria-pressed="${S.grupos.has(g)}">${marcaSVG(g)}${NOME[g]}</button>`).join('');
  const op = D.anos.map(a => `<option value="${a}">${a}</option>`).join('');
  if ($('f-ini').options.length !== D.anos.length) { $('f-ini').innerHTML = op; $('f-fim').innerHTML = op; }
  $('f-ini').value = S.ini; $('f-fim').value = S.fim;
  $('f-covid').checked = S.semCovid;
  $('f-atalhos').innerHTML = ATALHOS.map(([r, a, b]) => {
    const a0 = a == null ? anoMin() : a, b0 = b == null ? anoMax() : b;
    return `<button type="button" class="btn chip peq" data-a="${a0}" data-b="${b0}" aria-pressed="${S.ini === a0 && S.fim === b0}">${r}</button>`;
  }).join('');
  const ativos = [];
  if (sel().length !== 3) ativos.push(sel().length ? sel().map(g => NOME[g]).join(', ') : 'nenhuma doença');
  if (S.ini !== anoMin() || S.fim !== anoMax()) ativos.push(`${S.ini}–${S.fim}`);
  if (S.semCovid) ativos.push('sensibilidade: sem 2020–2021');
  $('ativos').innerHTML = `<span>${ativos.length ? 'Filtros ativos:' : 'Mostrando todas as doenças, 2015–2025.'}</span>` +
    ativos.map(t => `<span class="etiqueta${/sensib/.test(t) ? ' sens' : ''}">${esc(t)}</span>`).join('') +
    (ativos.length ? '<span class="acoes-filtro"><button type="button" class="btn peq" id="restaurar">Restaurar filtros</button></span>' : '');
  $('filtros-contagem').textContent = ativos.length ? `${ativos.length} ativo${ativos.length > 1 ? 's' : ''}` : 'padrão';
  $('f-mapa').innerHTML = sel().map(g => `<button type="button" class="btn chip peq" data-m="${g}" aria-pressed="${S.gMapa === g}">${marcaSVG(g)}${NOME[g]}</button>`).join('');
  void c;
}
function definirPeriodo(a0, a1, origem) {
  const [x, y] = Calc.intervaloValido(a0, a1, anoMin(), anoMax());
  const invertido = (+a0 > +a1);
  S.ini = x; S.fim = y;
  if (S.ano < x || S.ano > y) { S.ano = y; S.dia = null; }
  if (invertido) anunciar('O ano inicial era maior que o final; os dois foram trocados.');
  else if (origem) anunciar(`Período ${x}–${y}.`);
  S.zoom = null;
}

// ── URL ─────────────────────────────────────────────────────────────────────
function lerURL() {
  const h = location.hash.slice(1);
  const [aba, qs] = h.split('?');
  if (SECOES.includes(aba)) S.aba = aba;
  else if (aba && aba.startsWith('dm-')) S.aba = 'dados';
  if (!qs) return;
  const p = new URLSearchParams(qs);
  if (p.has('g')) { const g = p.get('g').split(',').filter(x => ORDEM.includes(x)); S.grupos = new Set(g); }
  if (p.has('de') || p.has('ate')) { const [x, y] = Calc.intervaloValido(p.get('de') || anoMin(), p.get('ate') || anoMax(), anoMin(), anoMax()); S.ini = x; S.fim = y; }
  if (p.get('sens') === '1') S.semCovid = true;
  if (p.get('elev') === '1') S.elevados = true;
  if (p.has('dia') && datas.includes(p.get('dia'))) { S.dia = p.get('dia'); S.ano = +S.dia.slice(0, 4); }
  else if (p.has('ano') && D.anos.includes(+p.get('ano'))) S.ano = +p.get('ano');
  if (ORDEM.includes(p.get('mapa'))) S.gMapa = p.get('mapa');
  if (p.get('esc') === 'comum') S.escala = 'comum';
  if (p.get('niv') === 'ano') S.nivel = 'ano';
  if (p.has('ca') && D.anos.includes(+p.get('ca'))) S.anoCalor = +p.get('ca');
  S.estacao = /^[0-3]$/.test(p.get('est') || '') ? +p.get('est') : null;
  if (D.calor && D.calor.disponivel && p.has('onda')) { const k = +p.get('onda') - 1, o = ondasDe(); if (o[k]) { S.onda = k; S.anoCalor = +o[k].inicio.slice(0, 4); } }
  if (p.get('ex') === 'dia_quente') S.expo = 'dia_quente';
}
function escreverURL() {
  const p = new URLSearchParams();
  if (sel().length !== 3) p.set('g', sel().join(','));
  if (S.ini !== anoMin()) p.set('de', S.ini);
  if (S.fim !== anoMax()) p.set('ate', S.fim);
  if (S.semCovid) p.set('sens', '1');
  if (S.aba === 'calendario') { if (S.dia) p.set('dia', S.dia); if (S.elevados) p.set('elev', '1'); }
  if (S.aba === 'sazonalidade' && S.gMapa !== 'resp') p.set('mapa', S.gMapa);
  if (S.aba === 'sazonalidade' && S.estacao != null) p.set('est', S.estacao);
  if (S.aba === 'visao-geral' && S.escala === 'comum') p.set('esc', 'comum');
  if (S.aba === 'dados' && S.nivel === 'ano') p.set('niv', 'ano');
  if (S.aba === 'ondas-calor' && D.calor && D.calor.disponivel) { if (S.onda != null) p.set('onda', S.onda + 1); else if (S.anoCalor) p.set('ca', S.anoCalor); if (S.expo !== 'onda') p.set('ex', S.expo); }
  const qs = p.toString();
  const novo = `#${S.aba}${qs ? '?' + qs : ''}`;
  if (location.hash !== novo) history.replaceState(null, '', novo);
}

// ── Navegação ───────────────────────────────────────────────────────────────
function moverIndicador() {
  const a = $('aba-' + S.aba), ind = $('indicador');
  if (!a || !ind) return;
  ind.style.width = a.offsetWidth + 'px';
  ind.style.transform = `translateX(${a.offsetLeft}px)`;
}
// Troca de aba com a View Transitions API; sem suporte ou com movimento reduzido, troca direto.
function mostrarAba(aba, rolar, depois) {
  const trocar = () => { trocarAba(aba, rolar); if (depois) depois(); };
  if (carregando || aba === S.aba || MOV.reduzido() || !document.startViewTransition) { trocar(); return; }
  const vt = document.startViewTransition(trocar);
  vt.ready.catch(() => {}); vt.finished.catch(() => {}); // interrompida por outra troca: o conteúdo já mudou
}
function trocarAba(aba, rolar) {
  S.aba = aba;
  SECOES.forEach(id => {
    const ativa = id === aba;
    $(id).classList.toggle('ativa', ativa);
    const t = $('aba-' + id);
    t.setAttribute('aria-selected', ativa);
    t.tabIndex = ativa ? 0 : -1;
  });
  moverIndicador();
  const abaAtiva = $('aba-' + aba), faixa = $('abas'); // no celular, traz a aba ativa para a tela
  faixa.scrollLeft = abaAtiva.offsetLeft - (faixa.clientWidth - abaAtiva.offsetWidth) / 2;
  if (rolar) {
    const alvo = $('filtros').getBoundingClientRect().top + scrollY - 8;
    const navAlt = document.querySelector('.nav').offsetHeight;
    if (scrollY > alvo - navAlt) scrollTo({top: Math.max(0, alvo - navAlt), behavior: 'auto'});
  }
  desenhar();
  anunciar(`Seção ${$('aba-' + aba).textContent}`);
}

// ── Desenho geral ───────────────────────────────────────────────────────────
function desenhar() {
  if (!D) return;
  filtros();
  if (S.aba === 'visao-geral') visaoGeral();
  if (S.aba === 'calendario') calendario();
  if (S.aba === 'sazonalidade') sazonalidade();
  if (S.aba === 'tendencias') tendencias();
  if (S.aba === 'ondas-calor') calor();
  if (S.aba === 'dados') dadosMetodo();
  montarAcoes();
  escreverURL();
  requestAnimationFrame(redimensionar);
}
function vazio(alvo, texto) {
  $(alvo).innerHTML = `<div class="vazio">${texto || 'Nenhuma doença selecionada. Escolha ao menos uma nos filtros.'}</div>`;
}

// ── Visão geral ─────────────────────────────────────────────────────────────
function indicesPeriodo() {
  const ex = excluidos(), out = [];
  for (let i = 0; i < datas.length; i++) { const a = anoDe(i); if (a >= S.ini && a <= S.fim && !ex.includes(a)) out.push(i); }
  return out;
}
function cartoes() {
  const c = cores();
  if (!sel().length && S.grupos.size === 0) { /* mostra os cartões apagados para poder religar */ }
  const idx = indicesPeriodo();
  const meses = Calc.mesesNoPeriodo(D.meses, S.ini, S.fim);
  $('kpis').innerHTML = ORDEM.map(g => {
    const ativo = S.grupos.has(g), so = ativo && S.grupos.size === 1;
    let tot = 0; for (const i of idx) tot += SR().diario[g][i];
    const e = est()[g];
    return `<button type="button" class="kpi${ativo ? '' : ' apagado'}" style="--cor:var(--${g})" data-kpi="${g}" aria-pressed="${so}"
        aria-label="${NOME[g]}: ${nf.format(tot)} internações em ${rotPeriodo()}. ${so ? 'Mostrando só este grupo; clique para mostrar os três.' : 'Clique para mostrar só este grupo.'}">
      <span class="kpi-topo">${marcaSVG(g)}${NOME[g]} <span class="cid">${CID[g]}</span><span class="dica-clique" aria-hidden="true">${so ? 'mostrar todos' : 'ver só este'}</span></span>
      <span class="kpi-valor num" style="display:block">${ativo ? nf.format(tot) : '–'}</span>
      <span class="kpi-det" style="display:block">internações em ${rotPeriodo()} · <span class="num">${ativo ? dec(idx.length ? tot / idx.length : NaN, 2) : '–'}</span> por dia</span>
      <span class="spark" id="sp-${g}" style="display:block" aria-hidden="true"></span>
      <span class="kpi-tend" style="display:block"><span class="rot">Tendência anual · ${rotCenario()}</span><br>
        Theil-Sen <b class="num">${sinal(e.mk.theil_sen)}/ano</b> (IC 95% ${dec(e.theil_sen_ic.inf)} a ${dec(e.theil_sen_ic.sup)}) · Mann-Kendall p ${fp(e.mk.p)}</span>
    </button>`;
  }).join('');
  ORDEM.forEach(g => {
    const ch = grafico('sp-' + g);
    ch.setOption({animation: false, grid: {left: 2, right: 2, top: 2, bottom: 2}, tooltip: {show: false},
      xAxis: {type: 'category', show: false, data: meses.map(i => D.meses[i])}, yAxis: {type: 'value', show: false, min: 0},
      series: [{type: 'line', data: meses.map(i => SR().mensal[g][i]), symbol: 'none', smooth: 0.3, silent: true,
        lineStyle: {color: c[g], width: 1.4}, areaStyle: {color: c[g], opacity: 0.13}}]}, true);
  });
}

function visaoGeral() {
  cartoes();
  const c = cores(), gs = sel();
  const meses = Calc.mesesNoPeriodo(D.meses, S.ini, S.fim);
  const rotulos = meses.map(i => `${MESES[+D.meses[i].slice(5) - 1]}/${D.meses[i].slice(0, 4)}`);
  const covid = S.ini <= 2021 && S.fim >= 2020;
  const u = anoMax();
  $('lead-mensal').textContent = `Total de internações em cada mês, ${S.ini}–${S.fim}. Clique num mês para abrir o calendário daquele mês. Para aproximar, use a barra abaixo do gráfico ou Ctrl + rolagem.`;
  $('info-mensal').textContent = covid ? 'Faixa cinza: 2020–2021, recorte analítico da análise de sensibilidade' : '';
  if (!gs.length) { grafico('g-mensal').clear(); $('tab-mensal').innerHTML = ''; descrever('g-mensal', 'Nenhuma doença selecionada.'); }
  else {
    const ch = grafico('g-mensal');
    let zoom = {start: 0, end: 100};
    if (S.zoom && rotulos.includes(S.zoom[0]) && rotulos.includes(S.zoom[1])) zoom = {startValue: S.zoom[0], endValue: S.zoom[1]};
    aplicar(ch, Object.assign(base(), {
      legend: {top: 0, right: 0, textStyle: {color: c.texto}, itemWidth: 18, itemHeight: 10},
      grid: {left: 52, right: 18, top: 40, bottom: 70},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', axisPointer: {type: 'line', lineStyle: {color: c.forte}},
        formatter: ps => `<b>${ps[0].axisValue}</b>${+ps[0].axisValue.slice(-4) === u ? ` <span style="color:${c.texto2}">(sujeito a revisão)</span>` : ''}<br>` +
          ps.map(p => `${p.marker}${p.seriesName}: <b>${nf.format(p.value)}</b>`).join('<br>')}),
      xAxis: eixoX(c, {type: 'category', data: rotulos, boundaryGap: false}),
      yAxis: eixoY(c, {name: 'internações no mês', nameTextStyle: {color: c.texto2, align: 'left', padding: [0, 0, 0, -30]}}),
      dataZoom: [Object.assign({type: 'inside', zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: false, moveOnMouseMove: false, preventDefaultMouseMove: false}, zoom),
        Object.assign({type: 'slider', height: 22, bottom: 12, borderColor: c.linha, textStyle: {color: c.texto2}, brushSelect: false,
          fillerColor: escuro() ? 'rgba(143,153,255,.14)' : 'rgba(29,78,216,.08)', handleStyle: {color: c.cartao, borderColor: c.forte},
          dataBackground: {lineStyle: {color: c.forte, opacity: .6}, areaStyle: {color: c.linha}}}, zoom)],
      series: gs.map((g, k) => ({name: NOME[g], type: 'line', data: meses.map(i => SR().mensal[g][i]),
        symbol: SIMBOLO[g], symbolSize: 6, showSymbol: true, showAllSymbol: 'auto', lineStyle: {width: 2, color: c[g]}, itemStyle: {color: c[g]},
        emphasis: {focus: 'series', lineStyle: {width: 3}}, blur: {lineStyle: {opacity: 0.18}, itemStyle: {opacity: 0.18}},
        markArea: (k === 0 && covid) ? {silent: true, itemStyle: {color: escuro() ? 'rgba(255,255,255,.05)' : 'rgba(15,23,42,.05)'},
          label: {color: c.texto2, position: 'insideTop', fontSize: 11}, data: [[{name: '2020–2021', xAxis: `Jan/${Math.max(2020, S.ini)}`}, {xAxis: `Dez/${Math.min(2021, S.fim)}`}]]} : {data: []}}))
    }));
    ch.off('datazoom');
    ch.on('datazoom', () => {
      const o = ch.getOption().dataZoom[0];
      S.zoom = (o.start === 0 && o.end === 100) ? null : [rotulos[o.startValue], rotulos[o.endValue]];
    });
    ch.getZr().off('click');
    ch.getZr().on('click', e => {
      const p = [e.offsetX, e.offsetY];
      if (!ch.containPixel('grid', p)) return;
      const k = Math.round(ch.convertFromPixel({xAxisIndex: 0}, p)[0]);
      if (k < 0 || k >= meses.length) return;
      const m = D.meses[meses[k]];
      S.ano = +m.slice(0, 4); S.dia = `${m}-01`;
      irPara('calendario');
    });
    const resumo = gs.map(g => {
      const v = meses.map(i => SR().mensal[g][i]); const mx = Math.max(...v); const k = v.indexOf(mx);
      return `${NOME[g]}: total ${nf.format(v.reduce((a, b) => a + b, 0))}, maior mês ${rotulos[k]} com ${nf.format(mx)}`;
    }).join('; ');
    descrever('g-mensal', `Gráfico de linhas das internações por mês, ${S.ini}–${S.fim}, ${resumo}.`);
    $('tab-mensal').innerHTML = tabelaHTML(['Mês', ...gs.map(g => NOME[g])], meses.map((i, k) => [rotulos[k], ...gs.map(g => SR().mensal[g][i])]),
      `Internações por mês, ${S.ini}–${S.fim}`);
  }
  anuais();
}

function anuais() {
  const c = cores(), gs = sel();
  const anos = D.anos.filter(a => a >= S.ini && a <= S.fim);
  const u = anoMax();
  document.querySelectorAll('[data-escala]').forEach(b => b.setAttribute('aria-pressed', b.dataset.escala === S.escala));
  $('lead-anual').textContent = `Clique num ano para abrir o calendário. ${S.escala === 'comum' ? 'Escala comum: as barras dos três grupos são comparáveis entre si.' : 'Escala própria em cada gráfico: as diarreicas são cerca de 40 vezes menos frequentes.'}` +
    (anos.includes(u) ? ` ${u} está sujeito a revisão (coleta com ${D.cobertura_janela[u]} de ${D.meses_extra_planejados} meses de arquivos posteriores).` : '');
  if (!gs.length) { vazio('g-anual'); return; }
  const tot = {}; gs.forEach(g => { const t = Calc.totaisAnuais(SR().diario[g], datas); tot[g] = anos.map(a => t[a]); });
  const max = Math.max(...gs.flatMap(g => tot[g]));
  const ids = gs.map(g => 'an-' + g);
  const existentes = ids.every(id => $(id));
  if (!existentes || $('g-anual').children.length !== gs.length) {
    $('g-anual').innerHTML = gs.map(g => cartaoGrafico('an-' + g, `Internações por ano · ${NOME[g]}`, `${marcaSVG(g)}${NOME[g]}`, 'amplia exporta', 'medio')).join('');
  }
  gs.forEach(g => {
    const ch = grafico('an-' + g);
    aplicar(ch, Object.assign(base(), {grid: {left: 46, right: 8, top: 14, bottom: 26},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', axisPointer: {type: 'shadow'},
        formatter: ps => `<b>${ps[0].axisValue}</b>${+ps[0].axisValue === u ? ' (sujeito a revisão)' : ''}<br>${nf.format(ps[0].value)} internações`}),
      xAxis: eixoX(c, {type: 'category', data: anos.map(String)}),
      yAxis: eixoY(c, S.escala === 'comum' ? {max: Math.ceil(max / 100) * 100} : {max: null}),
      series: [{type: 'bar', data: tot[g], barMaxWidth: 26, itemStyle: {color: c[g], borderRadius: [4, 4, 0, 0]},
        emphasis: {itemStyle: {color: c[g], shadowBlur: 0, borderColor: c.texto, borderWidth: 1}}, cursor: 'pointer'}]}));
    ch.off('click');
    ch.on('click', p => { S.ano = +p.name; S.dia = null; irPara('calendario'); });
    descrever('an-' + g, `Gráfico de barras: ${NOME[g]} por ano, ${S.ini}–${S.fim}. ` + anos.map((a, k) => `${a}: ${nf.format(tot[g][k])}`).join('; ') + '.');
  });
}

function comparacao() {
  const c = cores(), C = D.comparacao, gs = sel();
  if (!gs.length) { $('cmp-numeros').innerHTML = ''; return; }
  $('cmp-numeros').innerHTML = gs.map(g => {
    const t = C.total[g];
    return `<div class="numero"><small>${marcaSVG(g)} ${NOME[g]}</small><b class="num">+${nf.format(t.diferenca)} <span style="font-size:.7em">(${dec(t.diferenca_pct, 1)}%)</span></b>
      <small class="num">${nf.format(t.original)} na versão original → ${nf.format(t.corrigida)} na corrigida (${anoMin()}–${anoMax()})</small></div>`;
  }).join('');
  const serieAno = [];
  gs.forEach(g => {
    serieAno.push({name: `${NOME[g]} · original`, type: 'bar', data: C.por_ano[g].original, itemStyle: {color: c[g], opacity: 0.32}, barGap: '8%'});
    serieAno.push({name: `${NOME[g]} · corrigida`, type: 'bar', data: C.por_ano[g].corrigida, itemStyle: {color: c[g]}});
  });
  const tt = Object.assign(base().tooltip, {trigger: 'axis', axisPointer: {type: 'shadow'}});
  aplicar(grafico('g-cmp-ano'), Object.assign(base(), {grid: {left: 46, right: 8, top: 14, bottom: 26},
    tooltip: Object.assign({}, tt, {valueFormatter: v => nf.format(v)}),
    xAxis: eixoX(c, {type: 'category', data: D.anos.map(String)}), yAxis: eixoY(c), series: serieAno}));
  aplicar(grafico('g-cmp-mes'), Object.assign(base(), {grid: {left: 46, right: 8, top: 14, bottom: 26},
    tooltip: Object.assign({}, tt, {valueFormatter: v => nf.format(v) + ' internações'}),
    xAxis: eixoX(c, {type: 'category', data: MESES}), yAxis: eixoY(c),
    series: gs.map(g => ({name: NOME[g], type: 'bar', stack: 'r', data: C.recuperadas_por_mes_do_ano[g], itemStyle: {color: c[g]}}))}));
  const sz = [];
  gs.forEach(g => {
    sz.push({name: `${NOME[g]} · original`, type: 'line', data: C.sazonal_original[g], symbol: SIMBOLO[g], symbolSize: 6, lineStyle: {color: c[g], type: 'dotted', width: 2}, itemStyle: {color: c.cartao, borderColor: c[g], borderWidth: 1.5}});
    sz.push({name: `${NOME[g]} · corrigida`, type: 'line', data: C.sazonal_corrigida[g], symbol: SIMBOLO[g], symbolSize: 6, lineStyle: {color: c[g], width: 2}, itemStyle: {color: c[g]}});
  });
  aplicar(grafico('g-cmp-saz'), Object.assign(base(), {grid: {left: 42, right: 8, top: 14, bottom: 26},
    tooltip: Object.assign(base().tooltip, {trigger: 'axis', valueFormatter: v => dec(v, 2) + ' por dia'}),
    xAxis: eixoX(c, {type: 'category', data: MESES, boundaryGap: false}), yAxis: eixoY(c, {axisLabel: {color: c.texto2, formatter: v => v === 0 ? '0' : dec(v, 1)}}), series: sz}));
  const soma = a => a.reduce((x, y) => x + y, 0);
  const pctDez = g => { const r = C.recuperadas_por_mes_do_ano[g]; const t = soma(r); return t ? Math.round(r[11] / t * 100) : 0; };
  $('cmp-nota').innerHTML = `Barras claras e linhas pontilhadas: versão original; escuras e contínuas: corrigida. Série completa (${anoMin()}–${anoMax()}), não muda com o período.
    As internações recuperadas estão todas entre julho e dezembro (${gs.map(g => `${NOME[g].toLowerCase()}: ${pctDez(g)}% em dezembro`).join('; ')}).
    Por isso a versão original também distorcia a distribuição ao longo do ano: o fim do ano, que cai na primavera e no começo do verão, parecia ter menos internações. Em nenhum dia a série corrigida tem menos internações que a original.`;
  descrever('g-cmp-ano', `Barras dos totais anuais nas versões original e corrigida. ` + gs.map(g => `${NOME[g]}: ${nf.format(C.total[g].original)} na original e ${nf.format(C.total[g].corrigida)} na corrigida`).join('; ') + '.');
  descrever('g-cmp-mes', `Barras empilhadas das internações recuperadas por mês do ano: ` + MESES.map((m, k) => `${m} ${soma(gs.map(g => C.recuperadas_por_mes_do_ano[g][k]))}`).join(', ') + '.');
  descrever('g-cmp-saz', 'Linhas da média de internações por dia em cada mês nas versões original e corrigida; as duas coincidem de janeiro a junho e se afastam no fim do ano.');
  $('tab-cmp').innerHTML = tabelaHTML(['Ano', ...gs.flatMap(g => [`${NOME[g]} original`, `${NOME[g]} corrigida`, `${NOME[g]} diferença`])],
    D.anos.map((a, k) => [String(a), ...gs.flatMap(g => [C.por_ano[g].original[k], C.por_ano[g].corrigida[k], C.por_ano[g].corrigida[k] - C.por_ano[g].original[k]])]),
    'Internações por ano nas versões original e corrigida');
}

// ── Calendário ──────────────────────────────────────────────────────────────
function faixas(max, g) {
  const cortes = max <= 4 ? [1, 2, 3, 4] : max <= 9 ? [1, 3, 5, 7, 9] : [1, 3, 5, 8, 12];
  const r = rampa(g);
  const pecas = [{value: 0, label: '0', color: cores().zero}];
  cortes.forEach((lo, k) => {
    const hi = cortes[k + 1] ? cortes[k + 1] - 1 : null;
    const cor = r[Math.round(k * (r.length - 1) / Math.max(1, cortes.length - 1))];
    pecas.push(hi == null ? {gte: lo, label: `${lo}+`, color: cor} : lo === hi ? {value: lo, label: `${lo}`, color: cor} : {gte: lo, lte: hi, label: `${lo}–${hi}`, color: cor});
  });
  return pecas;
}
function corDaContagem(v, pecas) {
  for (const p of pecas) { if (p.value != null ? v === p.value : (v >= p.gte && (p.lte == null || v <= p.lte))) return p.color; }
  return pecas[pecas.length - 1].color;
}
function elevadosDe(g, ano) { return SR().elevados[g].filter(a => +a[0].slice(0, 4) === ano); }
function garantirDia() {
  const anos = D.anos.filter(a => a >= S.ini && a <= S.fim);
  if (!anos.includes(S.ano)) S.ano = anos[anos.length - 1];
  if (!S.dia || +S.dia.slice(0, 4) !== S.ano) S.dia = `${S.ano}-${S.dia ? S.dia.slice(5) : '01-01'}`;
  if (!datas.includes(S.dia)) S.dia = `${S.ano}-${S.dia.slice(5, 7)}-28`;
  if (!datas.includes(S.dia)) S.dia = `${S.ano}-01-01`;
}
function calendario() {
  garantirDia();
  const c = cores(), gs = sel();
  const anos = D.anos.filter(a => a >= S.ini && a <= S.fim);
  $('ano-valor').textContent = S.ano;
  $('ano-ant').disabled = S.ano <= anos[0]; $('ano-prox').disabled = S.ano >= anos[anos.length - 1];
  const [ya, ma] = S.dia.split('-');
  $('mes-valor').textContent = `${MESES[+ma - 1]}/${ya}`;
  $('mes-ant').disabled = S.dia.slice(0, 7) <= `${anos[0]}-01`; $('mes-prox').disabled = S.dia.slice(0, 7) >= `${anos[anos.length - 1]}-12`;
  const fd = $('f-dia'); fd.min = `${anos[0]}-01-01`; fd.max = `${anos[anos.length - 1]}-12-31`; fd.value = S.dia;
  $('f-elevados').checked = S.elevados;
  // diagnóstico
  $('t-diag').innerHTML = tabelaHTML(['Doença', `Dias sinalizados (${anoMin()}–${anoMax()})`, 'Esperados só pelo acaso no modelo', 'Variância/média dentro do mês'],
    ORDEM.map(g => { const x = SR().diagnostico_elevados[g]; return [NOME[g], x.observados, dec(x.esperados_ao_acaso, 1), dec(x.razao_var_media, 2)]; }),
    `Esperados ao acaso: soma de P(X ≥ limiar) em todos os dias, se as contagens seguissem exatamente o modelo. Variância/média acima de 1 indica mais variação que a de Poisson.`);
  if (!gs.length) { vazio('g-cal'); $('dia-cartoes').innerHTML = ''; $('mes-grade').innerHTML = ''; grafico('g-dia').clear(); return; }
  const precisa = $('g-cal').children.length !== gs.length || gs.some(g => !$('cal-' + g));
  if (precisa) $('g-cal').innerHTML = gs.map(g => cartaoGrafico('cal-' + g, `Calendário ${S.ano} · ${NOME[g]}`, `${marcaSVG(g)}${NOME[g]} <span class="info" id="cal-info-${g}"></span>`, 'amplia exporta', 'cal-graf')).join('');
  gs.forEach(g => {
    const vals = SR().diario[g];
    const dados = [];
    datas.forEach((d, i) => { if (anoDe(i) === S.ano) dados.push([d, vals[i]]); });
    const pecas = faixas(Math.max(...vals), g);
    const el = elevadosDe(g, S.ano);
    const total = dados.reduce((s, x) => s + x[1], 0);
    $('cal-info-' + g).textContent = `· ${nf.format(total)} em ${S.ano}` + (S.elevados ? ` · ${el.length} com contagem elevada` : '');
    const card = document.querySelector(`[data-grafico="cal-${g}"]`); if (card) card.dataset.titulo = `Calendário ${S.ano} · ${NOME[g]}`;
    const ch = grafico('cal-' + g);
    aplicar(ch, Object.assign(base(), {
      tooltip: Object.assign(base().tooltip, {formatter: x => {
        const [d, v] = x.value; const a = el.find(t => t[0] === d);
        return `<b>${dataBR(d)}</b>, ${SEMANA[new Date(d + 'T12:00:00Z').getUTCDay()]}<br>${NOME[g]}: <b>${nf.format(v)}</b> internaç${v === 1 ? 'ão' : 'ões'}` +
          (a && S.elevados ? `<br><span style="color:${c.texto2}">Contagem elevada (Poisson): média do mês ${dec(a[2], 2)}/dia; limiar ≥ ${a[3]}; P(X ≥ ${a[1]}) = ${fp(a[4])}</span>` : '');
      }}),
      visualMap: {type: 'piecewise', pieces: pecas, orient: 'horizontal', right: 0, top: 0, itemWidth: 11, itemHeight: 11, itemGap: 6,
        textStyle: {color: c.texto2, fontSize: 10.5}, seriesIndex: 0, selectedMode: false},
      calendar: {range: String(S.ano), top: 34, left: 30, right: 6, bottom: 6, cellSize: ['auto', 14], splitLine: {show: false},
        itemStyle: {borderColor: c.cartao, borderWidth: 2, color: c.zero},
        yearLabel: {show: false}, dayLabel: {firstDay: 1, nameMap: ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'], color: c.texto2, fontSize: 9.5},
        monthLabel: {nameMap: MESES, color: c.texto2, fontSize: 11}},
      series: [
        {type: 'heatmap', coordinateSystem: 'calendar', data: dados, cursor: 'pointer',
         emphasis: {itemStyle: {borderColor: c.texto, borderWidth: 1.5}}},
        {type: 'scatter', coordinateSystem: 'calendar', data: S.elevados ? el.map(a => [a[0], a[1]]) : [], symbol: 'circle', symbolSize: 11, silent: true, z: 3,
         itemStyle: {color: 'transparent', borderColor: c.texto, borderWidth: 1.6}},
        {type: 'scatter', coordinateSystem: 'calendar', data: +S.dia.slice(0, 4) === S.ano ? [[S.dia, 0]] : [], symbol: 'rect', symbolSize: [16, 16], silent: true, z: 4,
         itemStyle: {color: 'transparent', borderColor: c.texto, borderWidth: 2.4}}
      ]}));
    // a mesma data fica realçada nos outros calendários
    ch.off('mouseover'); ch.off('mouseout');
    ['mouseover', 'mouseout'].forEach(ev => ch.on(ev, x => { if (x.seriesType === 'heatmap') realcarData(g, x.dataIndex, ev === 'mouseover'); }));
    ch.off('click');
    ch.on('click', x => { if (x.seriesType === 'heatmap') { S.dia = x.value[0]; calendario(); escreverURL(); } });
    descrever('cal-' + g, `Calendário de ${S.ano} para ${NOME[g]}: ${nf.format(total)} internações; dia com mais internações: ${(() => { let m = dados[0]; dados.forEach(x => { if (x[1] > m[1]) m = x; }); return `${dataBR(m[0])} (${m[1]})`; })()}.` +
      (S.elevados ? ` ${el.length} dia(s) com contagem elevada segundo o modelo de Poisson.` : ''));
  });
  detalheDia();
  if (anoDesenhado && anoDesenhado !== S.ano) realcar($('g-cal'), anoDesenhado < S.ano ? 10 : -10);
  anoDesenhado = S.ano;
}
let anoDesenhado = null, diaDesenhado = null;
function realcarData(origem, indice, liga) {
  sel().forEach(g => { if (g !== origem && graficos['cal-' + g]) graficos['cal-' + g].dispatchAction({type: liga ? 'highlight' : 'downplay', seriesIndex: 0, dataIndex: indice}); });
}
function detalheDia() {
  const c = cores(), gs = sel();
  const i = datas.indexOf(S.dia);
  if (i < 0) return;
  const [yy, mm, dd] = S.dia.split('-');
  $('dia-titulo').textContent = `${+dd} de ${MESES_L[+mm - 1]} de ${yy}, ${SEMANA[new Date(S.dia + 'T12:00:00Z').getUTCDay()]}`;
  const mes = Calc.diasDoMes(datas, S.dia.slice(0, 7));
  $('dia-cartoes').innerHTML = gs.map(g => {
    const v = SR().diario[g][i];
    const media = mes.reduce((s, k) => s + SR().diario[g][k], 0) / mes.length;
    const el = S.elevados ? SR().elevados[g].find(a => a[0] === S.dia) : null;
    return `<div class="dia-cartao">${marcaSVG(g)}<small>${NOME[g]}</small><b class="num">${nf.format(v)}</b>
      <span></span><small>média do mês ${dec(media, 2)}/dia${el ? ` · contagem elevada (limiar ≥ ${el[3]})` : ''}</small></div>`;
  }).join('');
  // grade do mês
  const primeiro = new Date(`${S.dia.slice(0, 7)}-01T12:00:00Z`).getUTCDay();
  const desloc = (primeiro + 6) % 7; // semana começa na segunda
  const pecas = {}; gs.forEach(g => { pecas[g] = faixas(Math.max(...SR().diario[g]), g); });
  const cab = ['S', 'T', 'Q', 'Q', 'S', 'S', 'D'].map((d, k) => `<div class="cab" role="columnheader" aria-label="${['segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo'][k]}">${d}</div>`).join('');
  let celulas = '';
  for (let k = 0; k < desloc; k++) celulas += '<div aria-hidden="true"></div>';
  mes.forEach(k => {
    const d = datas[k], dia = +d.slice(8);
    const valores = gs.map(g => SR().diario[g][k]);
    const elev = S.elevados && gs.some(g => SR().elevados[g].some(a => a[0] === d));
    const fundo = gs.length === 1 ? corDaContagem(valores[0], pecas[gs[0]]) : null;
    const claroTexto = fundo && luminancia(fundo) < 0.38;
    const rotulo = `${dataLonga(d)}: ` + gs.map((g, n) => `${NOME[g].toLowerCase()} ${valores[n]}`).join(', ') + (elev ? ', com contagem elevada' : '');
    celulas += `<button type="button" role="gridcell" data-dia="${d}" aria-pressed="${d === S.dia}" tabindex="${d === S.dia ? 0 : -1}" aria-label="${rotulo}"
      ${fundo ? `style="background:${fundo};color:${claroTexto ? '#fff' : '#0f172a'}"` : ''}>
      <span class="d" ${fundo ? 'style="color:inherit;opacity:.85"' : ''}>${dia}</span>
      <span class="v">${gs.map((g, n) => `<span style="color:${fundo ? 'inherit' : `var(--${g})`}">${gs.length > 1 ? GLIFO[g] : ''}${valores[n]}</span>`).join('')}</span>
      ${elev ? '<span class="elev" aria-hidden="true">◆</span>' : ''}</button>`;
  });
  $('mes-grade').innerHTML = cab + celulas;
  $('legenda-mes').innerHTML = (gs.length > 1 ? gs.map(g => `<span><span style="color:var(--${g})">${GLIFO[g]}</span> ${NOME[g]}</span>`).join('') : `<span>Cor: intensidade das internações de ${NOME[gs[0]].toLowerCase()}</span>`) +
    (S.elevados ? '<span>◆ contagem elevada</span>' : '') + '<span>Setas do teclado mudam o dia</span>';
  // gráfico do mês
  const ch = grafico('g-dia');
  aplicar(ch, Object.assign(base(), {
    title: {text: `${MESES_L[+mm - 1]} de ${yy}, dia a dia`, textStyle: {color: c.texto, fontSize: 13, fontWeight: 600}, left: 0, top: 0},
    grid: {left: 32, right: 8, top: 30, bottom: 24},
    tooltip: Object.assign(base().tooltip, {trigger: 'axis', formatter: ps => `<b>${ps[0].axisValue}/${mm}/${yy}</b><br>` + ps.map(p => `${p.marker}${p.seriesName}: <b>${p.value}</b>`).join('<br>')}),
    xAxis: eixoX(c, {type: 'category', data: mes.map(k => datas[k].slice(8))}), yAxis: eixoY(c, {minInterval: 1}),
    series: gs.map((g, n) => ({name: NOME[g], type: 'line', data: mes.map(k => SR().diario[g][k]), symbol: SIMBOLO[g], symbolSize: 6,
      lineStyle: {width: 1.8, color: c[g]}, itemStyle: {color: c[g]}, emphasis: {focus: 'series'},
      markLine: n === 0 ? {silent: true, symbol: 'none', animation: false, lineStyle: {color: c.destaque, type: 'solid', width: 1.5, opacity: .6}, label: {show: false}, data: [{xAxis: dd}]} : {data: []}}))
  }));
  ch.off('click');
  ch.on('click', p => { S.dia = `${yy}-${mm}-${p.name}`; calendario(); escreverURL(); });
  descrever('g-dia', `Linhas das internações por dia em ${MESES_L[+mm - 1]} de ${yy}: ` + gs.map(g => `${NOME[g]} total ${mes.reduce((s, k) => s + SR().diario[g][k], 0)}`).join('; ') + '.');
  if (diaDesenhado && diaDesenhado !== S.dia) {
    realcar($('dia-cartoes'));
    if (diaDesenhado.slice(0, 7) !== S.dia.slice(0, 7)) realcar($('mes-grade'), diaDesenhado < S.dia ? 10 : -10);
  }
  diaDesenhado = S.dia;
}
function luminancia(hex) {
  const h = hex.replace('#', ''); const c = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(x => x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
function moverDia(delta) {
  const i = datas.indexOf(S.dia) + delta;
  if (i < 0 || i >= datas.length) return;
  const a = anoDe(i);
  if (a < S.ini || a > S.fim) return;
  S.dia = datas[i]; S.ano = a;
  calendario(); escreverURL();
  const b = document.querySelector(`#mes-grade [data-dia="${S.dia}"]`); if (b) b.focus();
}
function moverMes(delta) {
  let [a, m] = S.dia.split('-').map(Number);
  m += delta; if (m < 1) { m = 12; a--; } if (m > 12) { m = 1; a++; }
  if (a < S.ini || a > S.fim) return;
  const d = Math.min(+S.dia.slice(8), new Date(Date.UTC(a, m, 0)).getUTCDate());
  S.ano = a; S.dia = `${a}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  calendario(); escreverURL();
}

// ── Sazonalidade ────────────────────────────────────────────────────────────
function perfilPeriodo(g, anos, semZeros) {
  // média por estação do ano (com ou sem zeros), mínimo e máximo das médias anuais e seus anos
  const v = SR().diario[g], soma = [0, 0, 0, 0], n = [0, 0, 0, 0], somaZ = [0, 0, 0, 0], nZ = [0, 0, 0, 0];
  const anual = {};
  for (let i = 0; i < datas.length; i++) {
    const a = anoDe(i); if (!anos.includes(a)) continue;
    const e = Calc.estacao(datas[i]);
    soma[e] += v[i]; n[e]++;
    if (v[i] > 0) { somaZ[e] += v[i]; nZ[e]++; }
    const k = a * 4 + e; anual[k] = anual[k] || [0, 0]; anual[k][0] += v[i]; anual[k][1]++;
  }
  const media = soma.map((x, e) => n[e] ? x / n[e] : null), semz = somaZ.map((x, e) => nZ[e] ? x / nZ[e] : null);
  const min = [], max = [], amin = [], amax = [];
  for (let e = 0; e < 4; e++) {
    let lo = Infinity, hi = -Infinity, alo = null, ahi = null;
    anos.forEach(a => { const x = anual[a * 4 + e]; if (!x) return; const mm = x[0] / x[1]; if (mm < lo) { lo = mm; alo = a; } if (mm > hi) { hi = mm; ahi = a; } });
    min.push(lo); max.push(hi); amin.push(alo); amax.push(ahi);
  }
  return semZeros ? semz : {media, min, max, amin, amax};
}
function anosSaz() { return D.anos.filter(a => a >= S.ini && a <= S.fim && !excluidos().includes(a)); }
const DEF_ESTACOES = 'verão de 21/12 a 19/03, outono de 20/03 a 20/06, inverno de 21/06 a 21/09 e primavera de 22/09 a 20/12, como no relatório final';
const ICONE_EST = [
  '<circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/>',
  '<path d="M13.5 2.5C7 2.5 3.5 5.5 3.5 9.5c0 1.4.6 2.4 1.3 3 .8.6 1.8.9 2.9.9 4 0 5.8-4.4 5.8-10.9zM2.5 14.5C4 11 6.5 8.5 9.5 7"/>',
  '<path d="M8 1.5v13M2.4 4.75l11.2 6.5M13.6 4.75L2.4 11.25M6.3 2.8L8 4.5l1.7-1.7M6.3 13.2L8 11.5l1.7 1.7"/>',
  '<circle cx="8" cy="8" r="1.8"/><circle cx="8" cy="4" r="2.2"/><circle cx="12" cy="8" r="2.2"/><circle cx="8" cy="12" r="2.2"/><circle cx="4" cy="8" r="2.2"/>'
];
const foco = k => S.estacao == null || S.estacao === k ? 1 : 0.28;
function seletorEstacao(perfis) {
  $('f-estacao').innerHTML = ESTACOES.map((e, k) => `<button type="button" class="btn chip" data-est="${k}" aria-pressed="${S.estacao === k}"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" aria-hidden="true">${ICONE_EST[k]}</svg>${e}</button>`).join('');
  const k = S.estacao;
  $('res-estacao').innerHTML = k == null ? 'Escolha uma estação para destacá-la em todos os gráficos desta aba.' :
    `<b>${ESTACOES[k]}</b> (${ESTACAO_DATAS[k]}), média por dia em ${rotPeriodo()}: ` + sel().map(g => `${NOME[g].toLowerCase()} <b class="num">${dec(perfis[g].media[k], 2)}</b>`).join(', ') + '.';
}
function sazonalidade() {
  const c = cores(), gs = sel(), anos = anosSaz(), perfis = {};
  gs.forEach(g => { perfis[g] = perfilPeriodo(g, anos); });
  seletorEstacao(perfis);
  $('lead-saz').textContent = `Média de internações por dia em cada estação do ano (${DEF_ESTACOES}), contando os dias sem registro como zero (${rotPeriodo()}). As barras finas vão do ano com a menor ao ano com a maior média daquela estação. É uma descrição: não há teste estatístico da presença de sazonalidade.`;
  if (!gs.length) { vazio('g-saz'); vazio('g-zeros'); grafico('g-mapa').clear(); return; }
  if ($('g-saz').children.length !== gs.length || gs.some(g => !$('sz-' + g)))
    $('g-saz').innerHTML = gs.map(g => cartaoGrafico('sz-' + g, `Perfil por estação · ${NOME[g]}`, `${marcaSVG(g)}${NOME[g]}`, 'amplia exporta', 'medio')).join('');
  gs.forEach(g => {
    const s = perfis[g];
    const ch = grafico('sz-' + g);
    ch.group = 'saz';
    aplicar(ch, Object.assign(base(), {grid: {left: 42, right: 8, top: 34, bottom: 26},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', axisPointer: {type: 'shadow'}, formatter: a => {
        const k = a[0].dataIndex;
        return `<b>${ESTACOES[k]}</b> (${ESTACAO_DATAS[k]})<br>${rotPeriodo()}<br>média: <b>${dec(s.media[k], 2)}</b> internações por dia<br>` +
          `<span style="color:${c.texto2}">mínimo ${dec(s.min[k], 2)} (${s.amin[k]}) · máximo ${dec(s.max[k], 2)} (${s.amax[k]})</span>`;
      }}),
      xAxis: eixoX(c, {type: 'category', data: ESTACOES, axisLabel: {color: c.texto2, interval: 0}}),
      yAxis: eixoY(c, {name: 'internações/dia', nameTextStyle: {color: c.texto2, align: 'left', padding: [0, 0, 0, -30]}, axisLabel: {color: c.texto2, formatter: v => v === 0 ? '0' : dec(v, v < 1 ? 2 : 1)}}),
      series: [
        {name: 'média', type: 'bar', data: s.media.map((v, k) => ({value: v, itemStyle: {opacity: foco(k)}})), barMaxWidth: 46, itemStyle: {color: c[g], borderRadius: [4, 4, 0, 0]}, emphasis: {focus: 'self'}},
        {name: 'mínimo–máximo', type: 'custom', silent: true, encode: {x: 0, y: [1, 2]}, tooltip: {show: false}, z: 3,
          data: s.media.map((_, k) => [k, s.min[k], s.max[k]]),
          renderItem: (p, api) => {
            const lo = api.coord([api.value(0), api.value(1)]), hi = api.coord([api.value(0), api.value(2)]), w = 7;
            const st = {stroke: c.texto, lineWidth: 1.4, opacity: foco(p.dataIndex)};
            return {type: 'group', children: [
              {type: 'line', shape: {x1: lo[0], y1: lo[1], x2: hi[0], y2: hi[1]}, style: st},
              {type: 'line', shape: {x1: lo[0] - w, y1: lo[1], x2: lo[0] + w, y2: lo[1]}, style: st},
              {type: 'line', shape: {x1: hi[0] - w, y1: hi[1], x2: hi[0] + w, y2: hi[1]}, style: st}]};
          }}
      ]}));
    ch.off('updateAxisPointer');
    ch.on('updateAxisPointer', e => { const ax = e.axesInfo && e.axesInfo[0]; if (ax) destacarMesMapa(ax.value); });
    const kmax = s.media.indexOf(Math.max(...s.media)), kmin = s.media.indexOf(Math.min(...s.media));
    descrever('sz-' + g, `Perfil por estação de ${NOME[g]} (${rotPeriodo()}): maior média no ${ESTACOES_L[kmax]} (${dec(s.media[kmax], 2)} por dia), menor no ${ESTACOES_L[kmin]} (${dec(s.media[kmin], 2)}).`);
  });
  echarts.connect('saz');
  mapaCalor(anos);
  zeros(anos);
}
let mapaDados = null;
function mapaCalor(anos) {
  const c = cores();
  const g = sel().includes(S.gMapa) ? S.gMapa : sel()[0];
  S.gMapa = g;
  document.querySelectorAll('#f-mapa [data-m]').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === g));
  const M = Calc.mediasEstacoes(SR().diario[g], datas, anos);
  let max = 0; M.forEach(l => l.forEach(v => { if (v > max) max = v; }));
  const r = rampa(g);
  const corEm = t => { // interpolação na rampa para escolher a cor do texto
    const x = Math.max(0, Math.min(1, t)) * (r.length - 1), i = Math.floor(x), f = x - i;
    const a = r[i], b = r[Math.min(i + 1, r.length - 1)];
    const mix = k => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - f) + parseInt(b.slice(k, k + 2), 16) * f).toString(16).padStart(2, '0');
    return '#' + mix(1) + mix(3) + mix(5);
  };
  mapaDados = [];
  anos.forEach((a, y) => M[y].forEach((v, m) => {
    const fundo = corEm(max ? v / max : 0);
    mapaDados.push({value: [m, y, +v.toFixed(2)], itemStyle: {opacity: foco(m)}, label: {opacity: S.estacao == null || S.estacao === m ? 1 : 0, color: luminancia(fundo) < 0.36 ? '#ffffff' : '#0f172a'}});
  }));
  $('lead-mapa').textContent = `Média de internações por dia em cada estação de cada ano civil, ${rotPeriodo()}. O verão de cada ano reúne 01/01–19/03 e 21/12–31/12. Passe o cursor para destacar a linha e a coluna.`;
  $('info-mapa').innerHTML = `${marcaSVG(g)} ${NOME[g]} · internações por dia`;
  const card = document.querySelector('[data-grafico="g-mapa"]'); card.dataset.titulo = `Média de internações por dia, por estação · ${NOME[g]}`;
  $('g-mapa').style.height = (96 + 30 * anos.length) + 'px';
  const ch = grafico('g-mapa');
  ch.resize();
  aplicar(ch, Object.assign(base(), {grid: {left: 46, right: 10, top: 8, bottom: 62},
    tooltip: Object.assign(base().tooltip, {formatter: x => `<b>${ESTACOES[x.value[0]]} de ${anos[x.value[1]]}</b><br>${dec(x.value[2], 2)} internações por dia`}),
    xAxis: eixoX(c, {type: 'category', data: ESTACOES, splitArea: {show: false}, position: 'top', axisLine: {show: false}}),
    yAxis: {type: 'category', data: anos.map(String), inverse: true, axisLine: {show: false}, axisTick: {show: false}, axisLabel: {color: c.texto2}},
    visualMap: {min: 0, max: Math.max(max, 0.01), calculable: false, orient: 'horizontal', left: 'center', bottom: 4, itemHeight: 180, itemWidth: 10,
      inRange: {color: r}, textStyle: {color: c.texto2}, formatter: v => v === 0 ? '0' : dec(v, 1), text: ['mais', 'menos']},
    series: [{type: 'heatmap', data: mapaDados, label: {show: true, fontSize: 11, formatter: x => dec(x.value[2], innerWidth > 700 ? 2 : 1)},
      itemStyle: {borderColor: c.cartao, borderWidth: 2, borderRadius: 3},
      emphasis: {itemStyle: {borderColor: c.texto, borderWidth: 1.5}}, blur: {itemStyle: {opacity: 0.35}, label: {opacity: 0.5}}}]}));
  ch.off('mouseover'); ch.off('mouseout');
  ch.on('mouseover', p => {
    if (p.seriesType !== 'heatmap') return;
    const [m, y] = p.value;
    const idx = mapaDados.map((d, i) => (d.value[0] === m || d.value[1] === y) ? i : -1).filter(i => i >= 0);
    ch.dispatchAction({type: 'downplay', seriesIndex: 0});
    ch.dispatchAction({type: 'highlight', seriesIndex: 0, dataIndex: idx});
  });
  ch.on('mouseout', () => ch.dispatchAction({type: 'downplay', seriesIndex: 0}));
  let kmax = 0; mapaDados.forEach((d, i) => { if (d.value[2] > mapaDados[kmax].value[2]) kmax = i; });
  descrever('g-mapa', `Mapa de calor de ${NOME[g]}: média de internações por dia por estação e ano, ${rotPeriodo()}. Maior valor no ${ESTACOES_L[mapaDados[kmax].value[0]]} de ${anos[mapaDados[kmax].value[1]]} (${dec(mapaDados[kmax].value[2], 2)}).`);
  $('tab-mapa').innerHTML = tabelaHTML(['Ano', ...ESTACOES], anos.map((a, y) => [String(a), ...M[y].map(v => dec(v, 2))]), `Média de internações por dia, ${NOME[g]}`);
}
function destacarMesMapa(m) {
  const ch = graficos['g-mapa']; if (!ch || !mapaDados) return;
  ch.dispatchAction({type: 'downplay', seriesIndex: 0});
  ch.dispatchAction({type: 'highlight', seriesIndex: 0, dataIndex: mapaDados.map((d, i) => d.value[0] === m ? i : -1).filter(i => i >= 0)});
}
function zeros(anos) {
  const c = cores(), gs = sel();
  if ($('g-zeros').children.length !== gs.length || gs.some(g => !$('zr-' + g)))
    $('g-zeros').innerHTML = gs.map(g => cartaoGrafico('zr-' + g, `Média com e sem dias zerados · ${NOME[g]}`, `${marcaSVG(g)}${NOME[g]}`, 'amplia exporta', 'baixo')).join('');
  const linhas = ESTACOES.map(e => [e]);
  gs.forEach(g => {
    const com = perfilPeriodo(g, anos).media, sem = perfilPeriodo(g, anos, true);
    ESTACOES.forEach((e, k) => linhas[k].push(dec(com[k], 2), dec(sem[k], 2)));
    aplicar(grafico('zr-' + g), Object.assign(base(), {grid: {left: 38, right: 8, top: 30, bottom: 24},
      legend: {top: 0, right: 0, textStyle: {color: c.texto2, fontSize: 11}, itemWidth: 16, itemHeight: 8},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', axisPointer: {type: 'shadow'}, valueFormatter: v => dec(v, 2) + ' por dia'}),
      xAxis: eixoX(c, {type: 'category', data: ESTACOES, axisLabel: {color: c.texto2, interval: 0}}), yAxis: eixoY(c, {min: 0, axisLabel: {color: c.texto2, formatter: v => v === 0 ? '0' : dec(v, v < 1 ? 2 : 1)}}),
      series: [{name: 'com zeros (painel)', type: 'bar', data: com.map((v, k) => ({value: v, itemStyle: {opacity: foco(k)}})), barMaxWidth: 26, itemStyle: {color: c[g]}},
               {name: 'só dias com registro (relatório)', type: 'bar', data: sem.map((v, k) => ({value: v, itemStyle: {opacity: foco(k)}})), barMaxWidth: 26, itemStyle: {color: c.cartao, borderColor: c[g], borderWidth: 1.5, borderType: 'dashed'}}]}));
    descrever('zr-' + g, `${NOME[g]}: média de ${dec(com.reduce((a, b) => a + b, 0) / 4, 2)} por dia nas estações contando zeros, contra ${dec(sem.reduce((a, b) => a + b, 0) / 4, 2)} só com os dias com registro.`);
  });
  $('t-zeros').innerHTML = tabelaHTML(['Estação', ...gs.flatMap(g => [`${NOME[g]} com zeros`, `${NOME[g]} só dias com registro`])], linhas, `Internações por dia, ${rotPeriodo()}`);
}

const AJUDA = {
  sen: 'Mediana das inclinações entre todos os pares de anos. O intervalo supõe anos independentes e pode estar estreito demais.',
  mk: 'Testa se os totais tendem a subir ou descer, usando só a ordem dos anos. Tau vai de −1 a 1. Com 11 anos o teste tem pouco poder: p alto não prova ausência de tendência.',
  saz: 'Compara cada mês com o mesmo mês dos outros anos e leva em conta a correlação entre os meses (Hirsch e Slack, 1984). Não testa se existe sazonalidade.',
  holm: 'Valores-p corrigidos por serem 6 testes feitos juntos, para controlar a chance de algum falso positivo.'
};
const ajuda = (k, id, nome) => `<button type="button" class="ajuda" aria-label="O que é: ${nome}" aria-describedby="aj-${k}-${id}">?</button><span class="ajuda-txt" role="tooltip" id="aj-${k}-${id}">${AJUDA[k]}</span>`;
function alternarReta(mostrar) {
  S.reta = mostrar; $('f-reta').checked = mostrar;
  sel().forEach(g => { const ch = graficos['td-' + g]; if (ch) ch.dispatchAction({type: mostrar ? 'legendSelect' : 'legendUnSelect', name: 'Theil-Sen'}); });
}
// ── Tendências ──────────────────────────────────────────────────────────────
function tendencias() {
  const c = cores(), gs = sel();
  $('lead-tend').textContent = `Totais anuais (${rotCenario()}) e reta de Theil-Sen tracejada. Os testes usam a série completa ou o cenário de sensibilidade marcado nos filtros, não o período selecionado. O teste principal é o Mann-Kendall sazonal com dependência entre meses, sem ajuste, com o Mann-Kendall anual ao lado. O ajuste de Holm nos 6 testes é complementar; o sazonal supondo meses independentes, usado no relatório final, aparece ao lado.`;
  if (!gs.length) { vazio('g-tend'); $('t-mk').innerHTML = $('t-comp').innerHTML = $('t-sens').innerHTML = ''; return; }
  if ($('g-tend').children.length !== gs.length || gs.some(g => !$('td-' + g)))
    $('g-tend').innerHTML = gs.map(g => `<div class="cartao" data-grafico="td-${g}" data-titulo="Tendência anual · ${NOME[g]}">
      <div class="cartao-topo"><h3>${marcaSVG(g)}${NOME[g]}</h3><div class="cartao-acoes" data-acoes="amplia exporta"></div></div>
      <div class="tend-num" id="tn-${g}"></div><div class="graf baixo" id="td-${g}" role="img"></div></div>`).join('');
  gs.forEach(g => {
    const e = est()[g], mk = e.mk;
    $('tn-' + g).innerHTML = `<div><small>Inclinação de Theil-Sen ${ajuda('sen', g, 'inclinação de Theil-Sen')}</small><b class="num">${sinal(mk.theil_sen)}/ano</b><small>IC 95% ${dec(e.theil_sen_ic.inf)} a ${dec(e.theil_sen_ic.sup)}<sup>*</sup></small></div>
      <div><small>Mann-Kendall anual ${ajuda('mk', g, 'Mann-Kendall anual, tau e valor-p')}</small><b class="num">p ${fp(mk.p)}</b><small>tau ${dec(mk.tau, 3)} · ${mk.n} anos</small></div>
      <div><small>Mann-Kendall sazonal com dependência ${ajuda('saz', g, 'Mann-Kendall sazonal com dependência')}</small><b class="num">p ${fp(e.mk_sazonal_dependencia.p)}</b><small>${sinal(e.mk_sazonal.theil_sen)} internações/mês por ano</small></div>
      <div><small>Complementar: Holm${S.semCovid ? '' : ' (6 testes)'} ${ajuda('holm', g, 'ajuste de Holm')}</small><b class="num">${S.semCovid ? '–' : `anual ${fp(SR().holm[g + '_anual'])}`}</b><small>${S.semCovid ? 'só na série completa' : `sazonal ${fp(SR().holm[g + '_sazonal'])}`}</small></div>`;
    const ch = grafico('td-' + g);
    aplicar(ch, Object.assign(base(), {grid: {left: 46, right: 10, top: 26, bottom: 26},
      legend: {selected: {'Theil-Sen': S.reta}, top: 0, right: 0, textStyle: {color: c.texto2, fontSize: 11}, itemWidth: 18, itemHeight: 8},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', valueFormatter: v => v == null ? '–' : nf.format(Math.round(v))}),
      xAxis: eixoX(c, {type: 'category', data: e.anos.map(String)}), yAxis: eixoY(c, {scale: true}),
      series: [
        {name: 'Total observado', type: 'line', data: e.totais, symbol: SIMBOLO[g], symbolSize: 7, lineStyle: {width: 2, color: c[g]}, itemStyle: {color: c[g]}, emphasis: {focus: 'series'}, blur: {lineStyle: {opacity: 0.25}, itemStyle: {opacity: 0.25}}},
        {name: 'Theil-Sen', type: 'line', data: e.anos.map(a => mk.intercepto + mk.theil_sen * a), symbol: 'none', lineStyle: {width: 1.6, type: 'dashed', color: c.texto2}, itemStyle: {color: c.texto2}, emphasis: {focus: 'series', lineStyle: {width: 3, color: c.texto}}, blur: {lineStyle: {opacity: 0.2}}}
      ]}));
    ch.off('legendselectchanged');
    ch.on('legendselectchanged', x => { if (x.name === 'Theil-Sen') alternarReta(x.selected['Theil-Sen']); });
    descrever('td-' + g, `${NOME[g]}: totais anuais de ${e.anos[0]} a ${e.anos[e.anos.length - 1]} e reta de Theil-Sen com inclinação de ${dec(mk.theil_sen)} internações por ano; Mann-Kendall anual p ${fp(mk.p)}.`);
  });
  const H = SR().holm, semH = S.semCovid, MC = D.mk_anual_corrigido;
  $('t-mk').innerHTML = tabelaHTML(['Doença', 'Teste', 'Período', 'Tau', 'Valor-p', 'p com Holm (complementar)', 'Inclinação de Theil-Sen (IC 95%)'],
    gs.flatMap(g => { const e = est()[g]; return [
      [NOME[g], `Mann-Kendall anual (n = ${e.mk.n} anos)`, rotCenario(), dec(e.mk.tau, 3), fp(e.mk.p), semH ? '–' : fp(H[g + '_anual']),
        `${dec(e.mk.theil_sen)} (${dec(e.theil_sen_ic.inf)} a ${dec(e.theil_sen_ic.sup)})* internações/ano`],
      ['', 'Mann-Kendall sazonal com dependência (Hirsch e Slack, 1984)', rotCenario(), '–', fp(e.mk_sazonal_dependencia.p), semH ? '–' : fp(H[g + '_sazonal']),
        `${dec(e.mk_sazonal.theil_sen, 2)} (${dec(e.theil_sen_sazonal_ic_dependencia.inf, 2)} a ${dec(e.theil_sen_sazonal_ic_dependencia.sup, 2)}) internações/mês, por ano`],
      ['', 'Sazonal supondo meses independentes (Hirsch et al., 1982; relatório final)', rotCenario(), '–', fp(e.mk_sazonal.p), '–',
        `${dec(e.mk_sazonal.theil_sen, 2)} (${dec(e.theil_sen_sazonal_ic.inf, 2)} a ${dec(e.theil_sen_sazonal_ic.sup, 2)}) internações/mês, por ano`]]; }),
    `Análise principal <span class="selo">${rotCenario()}</span>`, true);
  const temMC = MC && !S.semCovid && MC.series.corrigida;
  $('t-comp').innerHTML = tabelaHTML(['Doença', 'Correlação entre anos seguidos', 'Autocorrelação dos resíduos mensais (lag 1)',
      ...(temMC ? ['MK anual corrigido: Hamed-Rao', 'Yue-Wang', 'Pré-branqueamento'] : [])],
    gs.map(g => { const e = est()[g], m = temMC ? MC.series.corrigida[g] : null; return [NOME[g], dec(e.autocorrelacao_anual.pearson_anos_seguidos, 2),
      dec(e.autocorrelacao_mensal.lag1, 2), ...(m ? [fp(m.hamed_rao), fp(m.yue_wang), fp(m.pre_branqueamento)] : [])]; }),
    `Autocorrelação e sensibilidade do teste anual <span class="selo comp">não usadas como resultado</span> <span class="selo">${rotCenario()}</span>`, true);
  $('nota-comp').innerHTML = `* O intervalo de Sen supõe anos independentes. Na série completa, a correlação entre anos seguidos é de ${dec(D.series.corrigida.estatisticas.completa.resp.autocorrelacao_anual.pearson_anos_seguidos, 2)} nas respiratórias e
    ${dec(D.series.corrigida.estatisticas.completa.cardio.autocorrelacao_anual.pearson_anos_seguidos, 2)} nas cardiovasculares, então o intervalo pode estar estreito demais; com 11 anos essa correlação também é muito incerta (limite aproximado de ±${dec(D.series.corrigida.estatisticas.completa.resp.autocorrelacao_anual.limite_95, 2)}).
    O teste sazonal principal inclui a correlação entre os meses, que é alta nos resíduos mensais; o intervalo sazonal da tabela principal também.
    O ajuste de Holm é complementar e cobre os 6 testes da série completa (3 anuais e 3 sazonais com dependência).
    As correções do Mann-Kendall anual para autocorrelação (calculadas com pymannkendall em <code>validacao/</code>) discordam muito entre si com 11 anos, por isso ficam só como sensibilidade.
    A escolha do teste sazonal com dependência como principal e do Holm como complementar foi feita depois de observar os dados, numa revisão do método.`;
  const cen = SR().estatisticas;
  const linha = (g, e, rot, nome) => [nome, rot, `${dec(e.mk.theil_sen)} (${dec(e.theil_sen_ic.inf)} a ${dec(e.theil_sen_ic.sup)})`, fp(e.mk.p), fp(e.mk_sazonal_dependencia.p), fp(e.mk_sazonal.p)];
  $('t-sens').innerHTML = tabelaHTML(['Doença', 'Cenário', 'Theil-Sen anual (IC 95%)', 'p anual', 'p sazonal com dependência', 'p sazonal supondo independência'],
    gs.flatMap(g => [linha(g, cen.completa[g], 'Série completa (principal)', NOME[g]), linha(g, cen.sem_2020_2021[g], 'Sem 2020–2021', ''),
      linha(g, cen.sem_2025[g], 'Sem 2025', '')]),
    `Análises de sensibilidade <span class="selo">${anoMin()}–${anoMax()}</span>`, true);
}

// ── Ondas de calor ──────────────────────────────────────────────────────────
const NIVEL = {amarelo: 'Amarelo (2 dias)', laranja: 'Laranja (3–4 dias)', vermelho: 'Onda de calor (5 dias ou mais)'};
const DESF = {resp: 'Respiratórias', cardio: 'Cardiovasculares', cardiorresp: 'Respiratórias + cardiovasculares'};
const EXPO = {onda: 'Dias em onda de calor', dia_quente: 'Qualquer dia quente'};
function coresCalor() {
  const e = escuro();
  return {quente: e ? '#F2766B' : '#B3261E',
          rampa: e ? ['#3a1f1c', '#7a2e24', '#c2452f', '#f2766b'] : ['#fde3dc', '#f6ad98', '#e0623f', '#b3261e'],
          amarelo: e ? '#E3B341' : '#B7860B', laranja: e ? '#F08A3C' : '#D2600F', vermelho: e ? '#F2766B' : '#B3261E',
          escolhida: e ? 'rgba(242,118,107,.34)' : 'rgba(179,38,30,.24)', faixa: e ? 'rgba(242,118,107,.16)' : 'rgba(179,38,30,.10)', curto: e ? 'rgba(227,179,65,.14)' : 'rgba(183,134,11,.10)'};
}
const refDia = iso => D.calor.referencia.valores[+iso.slice(5, 7) - 1];
function ondasDe(min) { return D.calor.episodios.filter(e => e.dias >= (min || D.calor.dias_onda)); }
function anoCalorPadrao() { const o = ondasDe(); return o.length ? +o[o.length - 1].inicio.slice(0, 4) : anoMax(); }
function calor() {
  const C = D.calor;
  if (!C || !C.disponivel) {
    $('lead-calor').textContent = 'Ondas de calor pelo critério do INMET: pelo menos 5 dias seguidos com a temperatura máxima 5 °C ou mais acima da média das máximas do mês.';
    $('calor-conteudo').innerHTML = `<div class="vazio" id="calor-vazio"><p><b>Os dados de temperatura ainda não foram incluídos.</b></p>
      <p>Para gerar esta seção, rode na raiz do repositório:</p><pre class="citacao">python clima/baixar_inmet.py
python painel/gerar_dados_html.py</pre>
      <p class="nota">O primeiro comando baixa os dados históricos das estações automáticas do INMET (2014–2025) e escolhe a estação mais próxima de Botucatu.
      Também aceita um arquivo diário do BDMEP: <code>python clima/baixar_inmet.py --bdmep arquivo.csv</code>.</p></div>`;
    return;
  }
  if (!S.anoCalor) S.anoCalor = anoCalorPadrao();
  const ondas = ondasDe(), curtos = C.episodios.filter(e => e.dias < C.dias_onda);
  const diasOnda = ondas.reduce((s, e) => s + e.dias, 0);
  const maisLonga = ondas.reduce((m, e) => (!m || e.dias > m.dias ? e : m), null);
  const est_ = C.estacao || {};
  const nomeRef = C.referencia.modo === 'normal' ? 'Normal Climatológica 1991–2020 do INMET' : `média das máximas diárias da estação, ${anoMin()}–${anoMax()}`;
  $('lead-calor').innerHTML = `Dia quente: temperatura máxima pelo menos ${dec(C.limiar_c, 0)} °C acima da média das máximas do mês (referência: ${esc(nomeRef)}).
    Onda de calor: ${C.dias_onda} dias quentes seguidos ou mais (critério do INMET). Sequências de 2 a 4 dias aparecem como episódios curtos, como nos alertas amarelo e laranja.
    A relação com as internações é exploratória: mostra associação, não causa, e a temperatura máxima é só uma das variáveis do estresse térmico.`;
  if (!$('calor-kpis')) {
    $('calor-conteudo').innerHTML = `
      <div class="kpis calor-kpis" id="calor-kpis"></div>
      <div class="bloco">
        <div class="secao-topo"><div><h2>Cada dia de ${anoMin()} a ${anoMax()}</h2><p class="lead">Diferença entre a temperatura máxima do dia e a média das máximas do mês. Contorno escuro: dia dentro de onda de calor. Selecione um dia para ver o ano.</p></div></div>
        ${cartaoGrafico('g-calor-faixa', 'Temperatura máxima diária em relação à média do mês', '<span class="info" id="info-calor-faixa"></span>', 'amplia exporta', 'calor-faixa')}
      </div>
      <div class="bloco">
        <div class="secao-topo"><div><h2>Temperatura e internações no ano</h2><p class="lead" id="lead-calor-ano"></p></div>
          <div class="campo"><span class="rot">Ano</span><div class="navegador">
            <button type="button" class="btn icone peq" id="calor-ano-ant" aria-label="Ano anterior"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M10 3L5 8l5 5"/></svg></button>
            <span class="valor num" id="calor-ano-valor" aria-live="polite"></span>
            <button type="button" class="btn icone peq" id="calor-ano-prox" aria-label="Próximo ano"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M6 3l5 5-5 5"/></svg></button></div></div></div>
        <div class="onda-nav" role="group" aria-label="Ondas de calor">
          <button type="button" class="btn icone peq" id="onda-ant" aria-label="Onda anterior"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M10 3L5 8l5 5"/></svg></button>
          <span class="onda-txt" id="onda-txt" aria-live="polite"></span>
          <button type="button" class="btn icone peq" id="onda-prox" aria-label="Próxima onda"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M6 3l5 5-5 5"/></svg></button>
          <button type="button" class="btn peq" id="onda-todas">Ver o ano inteiro</button></div>
        ${cartaoGrafico('g-calor-ano', 'Temperatura máxima e internações por dia', '<span class="info" id="info-calor-ano"></span>', 'zoom amplia exporta', '')}
      </div>
      <div class="bloco grade">
        ${cartaoGrafico('g-calor-anos', 'Ondas de calor e episódios curtos por ano', 'Episódios por ano', 'amplia exporta', 'medio')}
        <div class="cartao"><div class="cartao-topo"><h3>Ondas de calor</h3></div><div class="tabela" tabindex="0" id="t-ondas" aria-label="Ondas de calor"></div></div>
      </div>
      <div class="bloco">
        <div class="secao-topo"><div><h2>Internações nos dias seguintes</h2><p class="lead" id="lead-defas"></p></div>
          <div class="grupo" role="group" aria-label="Exposição" id="f-expo"></div></div>
        <div class="grade tres" id="g-defas"></div>
        <div class="bloco"><div class="tabela" tabindex="0" id="t-defas" aria-label="Razão de taxas acumulada"></div><p class="nota" id="nota-defas"></p></div>
      </div>
      <details class="caixa"><summary>Como foi calculado e limitações</summary><ul class="glossario" id="calor-metodo"></ul></details>`;
    $('calor-ano-ant').addEventListener('click', () => { S.onda = null; S.anoCalor--; calorAno(); escreverURL(); });
    $('calor-ano-prox').addEventListener('click', () => { S.onda = null; S.anoCalor++; calorAno(); escreverURL(); });
    $('onda-ant').addEventListener('click', () => escolherOnda(vizinhaOnda(-1)));
    $('onda-prox').addEventListener('click', () => escolherOnda(vizinhaOnda(1)));
    $('onda-todas').addEventListener('click', () => escolherOnda(null));
    $('t-ondas').addEventListener('click', e => { const b = e.target.closest('[data-onda]'); if (!b) return; escolherOnda(+b.dataset.onda); document.querySelector('.onda-nav').scrollIntoView({behavior: rolagem()}); });
    $('f-expo').addEventListener('click', e => { const b = e.target.closest('[data-ex]'); if (!b) return; S.expo = b.dataset.ex; calorDefasagem(); escreverURL(); anunciar(`Exposição: ${EXPO[S.expo]}.`); });
    montarAcoes($('calor-conteudo'));
  }
  // cartões
  const fontes = C.dias_por_fonte || {};
  const semDado = (fontes.sem_dado || 0), preench = (fontes.preenchida || 0);
  $('calor-kpis').innerHTML = [
    ['Ondas de calor', nf.format(ondas.length), `${nf.format(diasOnda)} dias no total${maisLonga ? `; a mais longa teve ${maisLonga.dias} dias (${dataBR(maisLonga.inicio)})` : ''}`],
    ['Episódios curtos', nf.format(curtos.length), `${curtos.filter(e => e.nivel === 'amarelo').length} de 2 dias e ${curtos.filter(e => e.nivel === 'laranja').length} de 3 a 4 dias`],
    ['Estação', esc(est_.codigo || '–'), `${esc(est_.nome || est_.estacao || '')}${est_.dist_km != null ? ` · ${dec(est_.dist_km, 0)} km de Botucatu` : ''}`],
    ['Dias sem temperatura', nf.format(semDado), preench ? `${nf.format(preench)} dias preenchidos com a estação ${esc((C.preenchimento || {}).estacao || '')}` : 'nenhum dia preenchido com outra estação']
  ].map(([t, v, d]) => `<div class="kpi estatico"><div class="kpi-topo">${t}</div><div class="kpi-valor num">${v}</div><div class="kpi-det">${d}</div></div>`).join('');
  calorFaixa(); calorAno(); calorAnos(); calorTabela(); calorDefasagem(); calorMetodo();
}
function calorFaixa() {
  const C = D.calor, cc = cores(), k = coresCalor();
  const emOnda = new Set();
  ondasDe().forEach(e => { let t = Date.parse(e.inicio + 'T00:00:00Z'); const f = Date.parse(e.fim + 'T00:00:00Z'); for (; t <= f; t += 864e5) emOnda.add(new Date(t).toISOString().slice(0, 10)); });
  const dados = [], marcas = [], anos = D.anos;
  const doyDe = d => Math.round((Date.parse(d + 'T00:00:00Z') - Date.parse(d.slice(0, 4) + '-01-01T00:00:00Z')) / 864e5);
  datas.forEach((d, i) => {
    const t = C.tmax[i]; if (t == null) return;
    const v = +(t - refDia(d)).toFixed(1);
    dados.push([doyDe(d), anos.indexOf(+d.slice(0, 4)), v, d]);
    if (emOnda.has(d)) marcas.push(d);
  });
  // um contorno por onda e por ano (a onda que atravessa o ano vira dois contornos)
  const caixas = [];
  ondasDe().forEach(e => {
    for (let a = +e.inicio.slice(0, 4); a <= +e.fim.slice(0, 4); a++) {
      const ini = e.inicio < `${a}-01-01` ? `${a}-01-01` : e.inicio, fim = e.fim > `${a}-12-31` ? `${a}-12-31` : e.fim;
      if (anos.includes(a)) caixas.push([doyDe(ini), doyDe(fim), anos.indexOf(a)]);
    }
  });
  $('info-calor-faixa').textContent = `${nf.format(dados.length)} dias com temperatura · ${nf.format(marcas.length)} em onda de calor`;
  const ch = grafico('g-calor-faixa');
  const inicioMes = MESES.map((m, j) => Math.round((Date.UTC(2015, j, 1) - Date.UTC(2015, 0, 1)) / 864e5));
  aplicar(ch, Object.assign(base(), {grid: {left: 44, right: 12, top: 26, bottom: 54},
    tooltip: Object.assign(base().tooltip, {formatter: x => { const [, , v, d] = x.value; const i = datas.indexOf(d);
      return `<b>${dataBR(d)}</b><br>Máxima ${dec(C.tmax[i], 1)} °C · média do mês ${dec(refDia(d), 1)} °C<br>Diferença <b>${sinal(v)} °C</b>${emOnda.has(d) ? '<br>Dentro de onda de calor' : v >= C.limiar_c ? '<br>Dia quente' : ''}${C.fonte[i] === 1 ? '<br><span style="opacity:.75">Valor preenchido com outra estação</span>' : ''}`; }}),
    xAxis: {type: 'category', data: Array.from({length: 366}, (_, j) => j), axisTick: {show: false}, axisLine: {show: false}, splitLine: {show: false},
      axisLabel: {color: cc.texto2, interval: j => inicioMes.includes(j), formatter: j => MESES[inicioMes.indexOf(+j)] || ''}},
    yAxis: {type: 'category', data: anos.map(String), inverse: true, axisLine: {show: false}, axisTick: {show: false}, axisLabel: {color: cc.texto2}},
    visualMap: {type: 'piecewise', dimension: 2, seriesIndex: 0, orient: 'horizontal', left: 'center', bottom: 4, itemWidth: 12, itemHeight: 12, textStyle: {color: cc.texto2, fontSize: 11}, selectedMode: false,
      pieces: [{lt: 0, label: 'abaixo da média', color: cc.zero}, {gte: 0, lt: 2.5, label: '0 a 2,5 °C', color: k.rampa[0]},
               {gte: 2.5, lt: C.limiar_c, label: `2,5 a ${dec(C.limiar_c, 0)} °C`, color: k.rampa[1]},
               {gte: C.limiar_c, lt: C.limiar_c + 3, label: `${dec(C.limiar_c, 0)} a ${dec(C.limiar_c + 3, 0)} °C (dia quente)`, color: k.rampa[2]},
               {gte: C.limiar_c + 3, label: `${dec(C.limiar_c + 3, 0)} °C ou mais`, color: k.rampa[3]}]},
    series: [{type: 'heatmap', data: dados, cursor: 'pointer', progressive: 0, itemStyle: {borderColor: cc.cartao, borderWidth: 0.5}},
             {type: 'custom', data: caixas, silent: true, z: 3, renderItem: (p, api) => {
               const a = api.coord([api.value(0), api.value(2)]), b = api.coord([api.value(1), api.value(2)]), w = api.size([1, 1]);
               return {type: 'rect', shape: {x: a[0] - w[0] / 2 - 1.5, y: a[1] - w[1] / 2 - 1, width: b[0] - a[0] + w[0] + 3, height: w[1] + 2, r: 2},
                       style: {fill: 'none', stroke: cc.texto, lineWidth: 1.6}}; }}]}));
  ch.off('click');
  ch.on('click', x => { if (x.seriesType === 'heatmap') { const d = x.value[3], k = ondasDe().findIndex(o => o.inicio <= d && o.fim >= d); S.anoCalor = +d.slice(0, 4); escolherOnda(k < 0 ? null : k); } });
  descrever('g-calor-faixa', `Faixas por ano, de ${anoMin()} a ${anoMax()}, com a diferença entre a máxima diária e a média do mês; ${ondasDe().length} ondas de calor, somando ${marcas.length} dias.`);
}
// Onda selecionada: o gráfico do ano aproxima o período dela (21 dias para cada lado)
function vizinhaOnda(passo) {
  const o = ondasDe();
  if (S.onda != null) return Math.min(Math.max(S.onda + passo, 0), o.length - 1);
  if (passo > 0) { const k = o.findIndex(e => +e.inicio.slice(0, 4) >= S.anoCalor); return k < 0 ? o.length - 1 : k; }
  let k = -1; o.forEach((e, j) => { if (+e.inicio.slice(0, 4) <= S.anoCalor) k = j; }); return Math.max(k, 0);
}
function escolherOnda(k) {
  const o = ondasDe();
  S.onda = k != null && o[k] ? k : null;
  if (S.onda != null) S.anoCalor = +o[k].inicio.slice(0, 4);
  calorAno(); escreverURL();
  if (S.onda == null) anunciar(`Ano ${S.anoCalor} inteiro.`);
}
function rotuloOnda() {
  const o = ondasDe(), e = o[S.onda];
  $('onda-txt').innerHTML = !o.length ? 'Nenhuma onda de calor no período.' : e ? `<b>Onda ${S.onda + 1} de ${o.length}</b> · ${dataBR(e.inicio)} a ${dataBR(e.fim)} · ${e.dias} dias · máxima de ${dec(e.tmax_max, 1)} °C` : `${o.length} ondas de calor. Use as setas para aproximar cada uma.`;
  $('onda-ant').disabled = !o.length || S.onda === 0; $('onda-prox').disabled = !o.length || S.onda === o.length - 1;
  $('onda-todas').hidden = !e;
  document.querySelectorAll('#t-ondas [data-onda]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.onda === S.onda));
}
function mediaMovel(v, j) { const out = []; for (let i = 0; i < v.length; i++) { let s = 0, n = 0; for (let q = i - j; q <= i + j; q++) if (q >= 0 && q < v.length) { s += v[q]; n++; } out.push(+(s / n).toFixed(2)); } return out; }
function calorAno() {
  const C = D.calor, cc = cores(), k = coresCalor(), a = Math.min(Math.max(S.anoCalor, anoMin()), anoMax());
  S.anoCalor = a;
  $('calor-ano-valor').textContent = a;
  $('calor-ano-ant').disabled = a <= anoMin(); $('calor-ano-prox').disabled = a >= anoMax();
  const idx = []; datas.forEach((d, i) => { if (+d.slice(0, 4) === a) idx.push(i); });
  const xs = idx.map(i => datas[i]);
  const tmax = idx.map(i => C.tmax[i]), lim = xs.map(d => +(refDia(d) + C.limiar_c).toFixed(2)), ref = xs.map(d => refDia(d));
  const R = D.series.corrigida.diario;
  const resp = mediaMovel(idx.map(i => R.resp[i]), 3), cardio = mediaMovel(idx.map(i => R.cardio[i]), 3);
  const escolhida = S.onda == null ? null : ondasDe()[S.onda];
  let zoom = {start: 0, end: 100};
  if (escolhida) zoom = {startValue: Math.max(0, xs.indexOf(escolhida.inicio) - 21), endValue: Math.min(xs.length - 1, (xs.includes(escolhida.fim) ? xs.indexOf(escolhida.fim) : xs.length - 1) + 21)};
  rotuloOnda();
  const eps = C.episodios.filter(e => +e.inicio.slice(0, 4) === a || +e.fim.slice(0, 4) === a);
  const areas = eps.map(e => [{xAxis: e.inicio < `${a}-01-01` ? xs[0] : e.inicio, itemStyle: {color: e.dias >= C.dias_onda ? (e === escolhida ? k.escolhida : k.faixa) : k.curto}}, {xAxis: e.fim > `${a}-12-31` ? xs[xs.length - 1] : e.fim}]);
  const nO = eps.filter(e => e.dias >= C.dias_onda).length;
  $('lead-calor-ano').textContent = `Temperatura máxima diária (INMET), média das máximas do mês e limiar de +${dec(C.limiar_c, 0)} °C; faixas vermelhas marcam ondas de calor e faixas amarelas, episódios curtos. Internações em média móvel de 7 dias, série corrigida. Para aproximar, use a barra abaixo do gráfico ou Ctrl + rolagem.`;
  $('info-calor-ano').textContent = `${a} · ${nO} onda${nO === 1 ? '' : 's'} de calor · ${eps.length - nO} episódio${eps.length - nO === 1 ? '' : 's'} curto${eps.length - nO === 1 ? '' : 's'}`;
  const card = document.querySelector('[data-grafico="g-calor-ano"]'); if (card) card.dataset.titulo = `Temperatura máxima e internações por dia, ${a}`;
  const ch = grafico('g-calor-ano');
  aplicar(ch, Object.assign(base(), {grid: [{left: 50, right: 14, top: 56, height: '37%'}, {left: 50, right: 14, top: '60%', bottom: 70}],
    axisPointer: {link: [{xAxisIndex: 'all'}]},
    legend: {top: 0, left: 0, textStyle: {color: cc.texto2, fontSize: 11}, itemWidth: 16, itemHeight: 8},
    tooltip: Object.assign(base().tooltip, {trigger: 'axis', formatter: ps => { const d = ps[0].axisValue, i = datas.indexOf(d), e = eps.find(x => x.inicio <= d && x.fim >= d);
      return `<b>${dataBR(d)}</b><br>` + ps.map(p => `${p.marker}${p.seriesName}: <b>${p.value == null ? '–' : dec(p.value, p.seriesIndex < 3 ? 1 : 2)}</b>`).join('<br>') +
        `<br><span style="opacity:.8">Internações no dia: respiratórias ${R.resp[i]}, cardiovasculares ${R.cardio[i]}</span>` + (e ? `<br><b>${e.dias >= C.dias_onda ? 'Onda de calor' : 'Episódio curto'}</b> de ${e.dias} dias` : ''); }}),
    xAxis: [eixoX(cc, {type: 'category', data: xs, gridIndex: 0, axisLabel: {show: false}}),
            eixoX(cc, {type: 'category', data: xs, gridIndex: 1, axisLabel: {color: cc.texto2, formatter: d => d.slice(8) === '01' ? MESES[+d.slice(5, 7) - 1] : escolhida && /[05]$/.test(d) && d.slice(8) !== '30' ? d.slice(8) : '', interval: 0}})],
    yAxis: [eixoY(cc, {gridIndex: 0, scale: true, axisLabel: {color: cc.texto2, formatter: v => `${v} °C`}}),
            eixoY(cc, {gridIndex: 1, min: 0, name: 'internações/dia', nameTextStyle: {color: cc.texto2, align: 'left', padding: [0, 0, 0, -30]}, axisLabel: {color: cc.texto2, formatter: v => dec(v, v < 10 ? 1 : 0)}})],
    dataZoom: [Object.assign({type: 'inside', xAxisIndex: [0, 1], zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: false, moveOnMouseMove: false, preventDefaultMouseMove: false}, zoom),
      Object.assign({type: 'slider', xAxisIndex: [0, 1], height: 20, bottom: 12, showDataShadow: false, brushSelect: false, borderColor: cc.linha, textStyle: {color: cc.texto2}, labelFormatter: (v, d) => d ? dataBR(d).slice(0, 5) : '',
        fillerColor: escuro() ? 'rgba(143,153,255,.14)' : 'rgba(29,78,216,.08)', handleStyle: {color: cc.cartao, borderColor: cc.forte}}, zoom)],
    series: [
      {name: 'Máxima do dia', type: 'line', data: tmax, symbol: 'none', connectNulls: false, lineStyle: {width: 1.4, color: k.quente}, itemStyle: {color: k.quente},
       markArea: {silent: true, data: areas}},
      {name: 'Média do mês', type: 'line', data: ref, step: 'middle', symbol: 'none', lineStyle: {width: 1.2, type: 'dashed', color: cc.texto2}, itemStyle: {color: cc.texto2}},
      {name: `Limiar (+${dec(C.limiar_c, 0)} °C)`, type: 'line', data: lim, step: 'middle', symbol: 'none', lineStyle: {width: 1.4, color: cc.texto}, itemStyle: {color: cc.texto}},
      {name: 'Respiratórias (7 dias)', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: resp, symbol: 'none', lineStyle: {width: 1.6, color: cc.resp}, itemStyle: {color: cc.resp},
       markArea: {silent: true, data: areas}},
      {name: 'Cardiovasculares (7 dias)', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: cardio, symbol: 'none', lineStyle: {width: 1.6, color: cc.cardio, type: [6, 3]}, itemStyle: {color: cc.cardio}}
    ]}));
  descrever('g-calor-ano', `Em ${a}: temperatura máxima diária com o limiar de dia quente e as internações respiratórias e cardiovasculares em média móvel de 7 dias; ${nO} onda(s) de calor e ${eps.length - nO} episódio(s) curto(s).`);
}
function calorAnos() {
  const C = D.calor, cc = cores(), k = coresCalor(), anos = D.anos.map(String);
  const s = ['amarelo', 'laranja', 'vermelho'].map(n => ({name: NIVEL[n], type: 'bar', stack: 'n', data: anos.map(a => C.por_ano[a][n]),
    itemStyle: {color: k[n], borderColor: cc.cartao, borderWidth: 1}, barMaxWidth: 26, emphasis: {focus: 'series'}}));
  aplicar(grafico('g-calor-anos'), Object.assign(base(), {grid: {left: 34, right: 8, top: 44, bottom: 26},
    legend: {top: 0, left: 0, textStyle: {color: cc.texto2, fontSize: 11}, itemWidth: 12, itemHeight: 10},
    tooltip: Object.assign(base().tooltip, {trigger: 'axis', formatter: ps => `<b>${ps[0].axisValue}</b><br>` + ps.map(p => `${p.marker}${p.seriesName}: <b>${p.value}</b>`).join('<br>') + `<br>Dias em onda de calor: ${C.por_ano[ps[0].axisValue].dias_em_onda}`}),
    xAxis: eixoX(cc, {type: 'category', data: anos}), yAxis: eixoY(cc, {minInterval: 1}), series: s}));
  grafico('g-calor-anos').off('click');
  grafico('g-calor-anos').on('click', p => { S.anoCalor = +p.name; escolherOnda(null); });
  descrever('g-calor-anos', 'Barras empilhadas com o número de episódios por ano: ' + anos.map(a => `${a}: ${C.por_ano[a].vermelho} onda(s)`).join('; ') + '.');
}
function calorTabela() {
  const C = D.calor, ondas = ondasDe();
  const oe = (e, g) => e.oe && e.oe[g] ? `${e.oe[g][0]} / ${dec(e.oe[g][1], 1)}` : '–';
  $('t-ondas').innerHTML = ondas.length ? tabelaHTML(['Início', 'Fim', 'Dias', 'Máxima (°C)', 'Acima da média (máx.)', 'Respiratórias obs./esp.', 'Cardiovasculares obs./esp.'],
    ondas.map(e => [dataBR(e.inicio), dataBR(e.fim), e.dias, dec(e.tmax_max, 1), `${sinal(e.excesso_max)} °C`, oe(e, 'resp'), oe(e, 'cardio')]),
    `Internações da onda até ${C.defasagem_max} dias depois (observadas) e as esperadas pela média diária dos dias não expostos do mesmo mês e ano.`)
    : '<p class="nota">Nenhuma onda de calor de 5 dias ou mais no período.</p>';
  $('t-ondas').querySelectorAll('tbody th').forEach((th, k) => { th.innerHTML = `<button type="button" class="elo" data-onda="${k}" aria-pressed="${S.onda === k}" aria-label="Aproximar a onda de ${th.textContent}">${th.textContent}</button>`; });
}
function calorDefasagem() {
  const C = D.calor, cc = cores(), k = coresCalor();
  if (!S.expo || !C.modelos[S.expo]) S.expo = 'onda';
  $('f-expo').innerHTML = Object.keys(EXPO).map(x => `<button type="button" class="btn chip peq" data-ex="${x}" aria-pressed="${S.expo === x}">${EXPO[x]}</button>`).join('');
  const M = C.modelos[S.expo];
  const nEv = S.expo === 'onda' ? `${ondasDe().length} ondas de calor` : `${C.episodios.reduce((s, e) => s + e.dias, 0)} dias quentes em sequências de 2 dias ou mais, além dos dias quentes isolados`;
  $('lead-defas').textContent = `Razão de taxas (RR) de internação no dia da exposição e nos ${C.defasagem_max} dias seguintes, comparando com dias do mesmo mês e ano, com ajuste por dia da semana. RR acima de 1 indica mais internações depois da exposição. Exposição: ${EXPO[S.expo].toLowerCase()} (${nEv}).`;
  const gs = Object.keys(DESF).filter(g => M[g]);
  if ($('g-defas').children.length !== gs.length || gs.some(g => !$('df-' + g)))
    $('g-defas').innerHTML = gs.map(g => cartaoGrafico('df-' + g, `Razão de taxas por defasagem · ${DESF[g]}`, `${g === 'cardiorresp' ? '' : marcaSVG(g)}${DESF[g]}`, 'amplia exporta', 'medio')).join('');
  montarAcoes($('g-defas'));
  gs.forEach(g => {
    const L = M[g].lags, cor = g === 'cardiorresp' ? cc.texto : cc[g];
    const maxY = Math.max(1.5, ...L.map(l => l[3])), minY = Math.min(0.67, ...L.map(l => l[2]));
    aplicar(grafico('df-' + g), Object.assign(base(), {grid: {left: 44, right: 10, top: 16, bottom: 40},
      tooltip: Object.assign(base().tooltip, {trigger: 'axis', formatter: ps => { const l = L[ps[0].dataIndex];
        return `<b>Defasagem de ${l[0]} dia${l[0] === 1 ? '' : 's'}</b><br>RR ${dec(l[1], 2)} (IC 95% ${dec(l[2], 2)} a ${dec(l[3], 2)})<br>p ${fp(l[4])} · ${nf.format(l[5])} dias expostos`; }}),
      xAxis: eixoX(cc, {type: 'category', data: L.map(l => String(l[0])), name: 'dias depois da exposição', nameLocation: 'middle', nameGap: 26, nameTextStyle: {color: cc.texto2}}),
      yAxis: eixoY(cc, {type: 'log', min: +(minY * 0.95).toFixed(2), max: +(maxY * 1.05).toFixed(2), axisLabel: {color: cc.texto2, formatter: v => dec(v, 1)}}),
      series: [
        {name: 'IC 95%', type: 'custom', data: L.map((l, j) => [j, l[2], l[3]]), z: 2,
         renderItem: (params, api) => { const x = api.coord([api.value(0), api.value(1)]), y = api.coord([api.value(0), api.value(2)]), w = 5;
           return {type: 'group', children: [{type: 'line', shape: {x1: x[0], y1: x[1], x2: y[0], y2: y[1]}, style: {stroke: cor, lineWidth: 1.4}},
             {type: 'line', shape: {x1: x[0] - w, y1: x[1], x2: x[0] + w, y2: x[1]}, style: {stroke: cor, lineWidth: 1.4}},
             {type: 'line', shape: {x1: y[0] - w, y1: y[1], x2: y[0] + w, y2: y[1]}, style: {stroke: cor, lineWidth: 1.4}}]}; }},
        {name: 'RR', type: 'scatter', data: L.map(l => l[1]), symbol: g === 'cardiorresp' ? 'diamond' : SIMBOLO[g], symbolSize: 9, itemStyle: {color: cor}, z: 3,
         markLine: {silent: true, symbol: 'none', label: {show: false}, lineStyle: {color: cc.texto2, type: 'dashed', width: 1}, data: [{yAxis: 1}]}}
      ]}));
    const a = M[g].acumulado;
    descrever('df-' + g, `${DESF[g]}: razão de taxas por defasagem de 0 a ${C.defasagem_max} dias; acumulada ${dec(a.rr, 2)} (IC 95% ${dec(a.inf, 2)} a ${dec(a.sup, 2)}).`);
  });
  $('t-defas').innerHTML = tabelaHTML(['Desfecho', `RR acumulado 0–${C.defasagem_max} dias (IC 95%)`, 'Valor-p', 'Maior RR por defasagem', 'Dispersão', 'Dias no modelo'],
    gs.map(g => { const r = M[g], a = r.acumulado, top = r.lags.reduce((m, l) => l[1] > m[1] ? l : m, r.lags[0]);
      return [DESF[g], `${dec(a.rr, 2)} (${dec(a.inf, 2)} a ${dec(a.sup, 2)})`, fp(a.p), `${dec(top[1], 2)} no dia ${top[0]}`, dec(r.dispersao, 2), nf.format(r.dias_no_modelo)]; }),
    `Exposição: ${EXPO[S.expo].toLowerCase()} <span class="selo">exploratório</span>`);
  const ot = C.observado_esperado_total || {};
  $('nota-defas').innerHTML = `Regressão de Poisson com sobredispersão (quasi-Poisson), um coeficiente por defasagem, estratos de ano e mês (controlam sazonalidade e tendência) e dia da semana. O RR acumulado soma as ${C.defasagem_max + 1} defasagens.
    Com poucas ondas, os intervalos são largos e o teste tem pouco poder: um intervalo que inclui 1 não mostra ausência de efeito. São ${1 + C.defasagem_max} defasagens × 3 desfechos × 2 exposições, sem ajuste para múltiplos testes.` +
    (ot.cardiorresp ? ` Somando todas as ondas, do início a ${C.defasagem_max} dias depois: ${nf.format(ot.cardiorresp[0])} internações respiratórias e cardiovasculares observadas, contra ${dec(ot.cardiorresp[1], 1)} esperadas.` : '');
}
function calorMetodo() {
  const C = D.calor, e = C.estacao || {}, p = C.preenchimento;
  const ref = C.referencia.valores.map((v, j) => `${MESES[j]} ${dec(v, 1)}`).join(' · ');
  const sens = C.sensibilidade_referencia;
  $('calor-metodo').innerHTML = [
    ['Fonte', `${esc(C.origem || 'INMET')}; estação ${esc(e.codigo || '')} ${esc(e.nome || '')}${e.dist_km != null ? `, a ${dec(e.dist_km, 0)} km do centro de Botucatu` : ''}. Máxima diária: maior valor horário do dia local (UTC−3), com pelo menos 18 horas válidas.`],
    ['Dias sem dado', p ? `preenchidos com a estação ${esc(p.estacao)} (${esc(p.nome || '')}, ${dec(p.dist_km, 0)} km) mais a diferença média entre as duas no mesmo mês do ano. Um dia que continua sem dado interrompe a sequência.` : 'não foram preenchidos; um dia sem dado interrompe a sequência.'],
    ['Média das máximas do mês', `${C.referencia.modo === 'normal' ? 'Normal Climatológica 1991–2020 do INMET' : `média das máximas diárias da própria estação em ${anoMin()}–${anoMax()} (a normal 1991–2020 pode substituir esta referência; veja clima/LEIA-ME.md)`}: ${ref} °C.` +
      (sens ? ` Com a média do próprio período, seriam ${sens.ondas} ondas e ${sens.episodios} episódios.` : '')],
    ['Níveis', 'os alertas do INMET se sobrepõem no texto (2 a 3 dias, 3 a 5 dias, mais de 5 dias). Aqui cada limite vai para o nível mais grave: 2 dias amarelo, 3 a 4 dias laranja e 5 dias ou mais onda de calor, como na definição de onda do INMET.'],
    ['Episódio que atravessa o ano', 'conta no ano em que começa.'],
    ['Limitações', 'a temperatura máxima é só uma parte do estresse térmico: umidade, temperatura mínima (noites quentes), vento e radiação não entram, nem poluição e queimadas. Uma estação não representa todo o município. As internações são contagens absolutas pela data de internação, sem faixa etária, e não contam atendimentos fora do SUS. É um estudo ecológico de série temporal: associação não é causa.']
  ].map(([t, x]) => `<li><b>${t}</b>${x}</li>`).join('');
}

// ── Tabelas ─────────────────────────────────────────────────────────────────
function tabelaHTML(cab, linhas, legenda, grupos) {
  const fmt = v => typeof v === 'number' ? nf.format(v) : esc(v);
  return `<table>${legenda ? `<caption>${legenda}</caption>` : ''}<thead><tr>${cab.map((c, k) => `<th scope="col" class="${k ? '' : 'txt'}">${c}</th>`).join('')}</tr></thead><tbody>` +
    linhas.map((l, n) => `<tr class="${grupos && n && l[0] ? 'grupo-ini' : ''}">${l.map((v, k) => k ? `<td>${fmt(v)}</td>` : `<th scope="row" class="txt" style="font-weight:${l[0] ? 600 : 400}">${fmt(v)}</th>`).join('')}</tr>`).join('') + '</tbody></table>';
}

// ── Dados e método ──────────────────────────────────────────────────────────
const EXPORTACOES = [
  ['internacoes_diarias.csv', 'Contagem por dia (com zeros), por grupo'],
  ['internacoes_mensais.csv', 'Total por mês'],
  ['internacoes_anuais.csv', 'Total por ano'],
  ['sazonalidade.csv', 'Média de internações por dia em cada estação do ano, mínimo, máximo e anos, com e sem zeros, por cenário'],
  ['estatisticas.csv', 'Mann-Kendall, Theil-Sen, intervalos e Holm, principais e do relatório final, por cenário'],
  ['comparacao_extratores.csv', 'Total por mês no extrator do relatório final e no corrigido, e a diferença'],
  ['metadados.json', 'Versão, data da coleta, fonte, período, unidade e descrição de cada arquivo'],
];
function linhasPeriodo() {
  const gs = sel();
  if (S.nivel === 'ano') {
    const anos = D.anos.filter(a => a >= S.ini && a <= S.fim);
    const t = {}; gs.forEach(g => { t[g] = Calc.totaisAnuais(SR().diario[g], datas); });
    return {cab: ['Ano', ...gs.map(g => NOME[g])], linhas: anos.map(a => [String(a), ...gs.map(g => t[g][a])])};
  }
  const meses = Calc.mesesNoPeriodo(D.meses, S.ini, S.fim);
  return {cab: ['Mês', ...gs.map(g => NOME[g])], linhas: meses.map(i => [D.meses[i], ...gs.map(g => SR().mensal[g][i])])};
}
function csvPeriodo() {
  const {cab, linhas} = linhasPeriodo();
  return [[`# Internações SIH/SUS de residentes de Botucatu/SP; unidade: internações (AIH) por ${S.nivel === 'ano' ? 'ano' : 'mês'}; período ${S.ini}-${S.fim}; dados ${D.versao_dados}; coleta ${D.data_coleta}; fonte DATASUS`], cab, ...linhas].map(l => l.join(';')).join('\n');
}
function dadosMetodo() {
  $('disponiveis').innerHTML = `<ul>
    <li><b>Série diária</b>, versão ${esc(D.versao_dados)}: contagem de ${dataBR(D.inicio)} a ${dataBR(D.fim)} nos três grupos, com zeros, do extrator corrigido.</li>
    <li><b>Resultados estatísticos</b> das análises principais, do teste sazonal supondo independência (relatório final) e de sensibilidade (cenários: série completa, sem 2020–2021, sem 2025).</li>
    <li><b>Comparação com o extrator do relatório final</b>, na seção <a href="#dm-correcao">Correção do extrator</a>.</li>
    <li><b>Registro da coleta:</b> arquivos RD lidos, ausentes (${D.arquivos_ausentes.map(esc).join(', ') || 'nenhum'}) e cobertura da janela posterior de cada ano, em
      <a href="${REPO}/blob/main/dados/corrigida/coleta_versao.json">coleta_versao.json</a>.</li>
    <li>Os dados publicados são agregados por dia, sem identificação de pacientes.</li></ul>`;
  const exps = EXPORTACOES.concat(D.calor && D.calor.disponivel ? [
    ['temperatura_ondas_calor_diaria.csv', 'Temperatura máxima diária (INMET), média do mês, limiar de dia quente, dia em onda e origem do dado'],
    ['ondas_calor_episodios.csv', 'Ondas de calor e episódios curtos; internações observadas e esperadas em cada onda'],
    ['ondas_calor_defasagem.csv', 'Razão de taxas por defasagem de 0 a 7 dias e acumulada']] : []);
  $('lista-exportacoes').innerHTML = exps.map(([f, t]) => `<li><a href="exportacoes/${f}" download><span class="arq">${f}</span><small>${t}</small></a></li>`).join('') +
    `<li><a href="dados.json" download><span class="arq">dados.json</span><small>Tudo o que o painel desenha (esquema em painel/gerar_dados_html.py)</small></a></li>`;
  document.querySelectorAll('[data-nivel]').forEach(b => b.setAttribute('aria-pressed', b.dataset.nivel === S.nivel));
  if (!sel().length) { vazio('t-dados'); }
  else {
    const {cab, linhas} = linhasPeriodo();
    $('t-dados').innerHTML = tabelaHTML(cab, linhas, `<span class="nota">${S.ini}–${S.fim}, internações por ${S.nivel === 'ano' ? 'ano' : 'mês'}</span>`);
  }
  comparacao();
  $('baixar').href = 'data:text/csv;charset=utf-8,' + encodeURIComponent('\ufeff' + csvPeriodo());
  $('baixar').setAttribute('download', `internacoes_botucatu_${S.nivel}_${S.ini}-${S.fim}.csv`);
  if (!$('fluxo').dataset.ok) {
    fetch('assets/fluxograma_pipeline.svg').then(r => r.text()).then(t => {
      if (/^\s*<svg[\s>]/.test(t)) { $('fluxo').innerHTML = t; $('fluxo').dataset.ok = 1; }
    }).catch(() => {});
  }
}
function copiar(texto, alvo, ok) {
  const feito = () => { $(alvo).textContent = ok; $(alvo).classList.add('ok'); anunciar(ok); setTimeout(() => { $(alvo).textContent = ''; $(alvo).classList.remove('ok'); }, 2600); };
  const falha = () => { $(alvo).textContent = 'Não deu para copiar neste navegador.'; };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(feito, falha); else falha();
}

// ── Eventos ─────────────────────────────────────────────────────────────────
function irParaBloco(id) {
  const el = $(id); if (!el) return;
  const d = el.querySelector(':scope > details'); if (d) d.open = true;
  el.scrollIntoView({behavior: rolagem()});
}
// Índice de Dados e método: marca o bloco que está sendo lido
function acompanharIndice() {
  if (!window.IntersectionObserver) return;
  const elos = new Map([...document.querySelectorAll('.indice a')].map(a => [a.getAttribute('href').slice(1), a])), vis = new Set();
  const io = new IntersectionObserver(es => {
    es.forEach(e => e.isIntersecting ? vis.add(e.target.id) : vis.delete(e.target.id));
    const atual = [...elos.keys()].find(id => vis.has(id));
    if (atual) elos.forEach((a, id) => id === atual ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  }, {rootMargin: '-80px 0px -55% 0px'});
  elos.forEach((_, id) => { if ($(id)) io.observe($(id)); });
}
function irPara(aba) { if (S.aba === aba) { desenhar(); return; } mostrarAba(aba, true); }
function ligarEventos() {
  addEventListener('hashchange', () => {
    const antes = S.aba; lerURL();
    const nova = S.aba, h = location.hash.slice(1).split('?')[0];
    const rolar = () => { if (h.startsWith('dm-')) irParaBloco(h); };
    if (nova !== antes) { S.aba = antes; mostrarAba(nova, true, rolar); } else { desenhar(); rolar(); }
  });
  const abas = [...document.querySelectorAll('#abas [role=tab]')];
  abas.forEach((t, k) => {
    t.addEventListener('click', e => { e.preventDefault(); mostrarAba(t.getAttribute('href').slice(1), true); });
    t.addEventListener('keydown', e => {
      let n = null;
      if (e.key === 'ArrowRight') n = (k + 1) % abas.length;
      if (e.key === 'ArrowLeft') n = (k - 1 + abas.length) % abas.length;
      if (e.key === 'Home') n = 0;
      if (e.key === 'End') n = abas.length - 1;
      if (n != null) { e.preventDefault(); abas[n].focus(); mostrarAba(abas[n].getAttribute('href').slice(1), false); }
    });
  });
  document.querySelectorAll('[data-ir]').forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); mostrarAba('dados', false, () => requestAnimationFrame(() => irParaBloco(a.dataset.ir)));
  }));
  document.querySelectorAll('.indice a').forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); irParaBloco(a.getAttribute('href').slice(1));
  }));
  $('f-grupos').addEventListener('click', e => {
    const b = e.target.closest('[data-g]'); if (!b) return;
    const g = b.dataset.g; S.grupos.has(g) ? S.grupos.delete(g) : S.grupos.add(g);
    anunciar(`${NOME[g]} ${S.grupos.has(g) ? 'mostrado' : 'escondido'}.`);
    desenhar();
  });
  $('kpis').addEventListener('click', e => {
    const b = e.target.closest('[data-kpi]'); if (!b) return;
    const g = b.dataset.kpi;
    if (S.grupos.size === 1 && S.grupos.has(g)) { S.grupos = new Set(ORDEM); anunciar('Mostrando os três grupos.'); }
    else { S.grupos = new Set([g]); anunciar(`Mostrando só ${NOME[g].toLowerCase()}.`); }
    desenhar();
    const novo = document.querySelector(`[data-kpi="${g}"]`); if (novo) novo.focus();
  });
  $('f-estacao').addEventListener('click', e => {
    const b = e.target.closest('[data-est]'); if (!b) return;
    const k = +b.dataset.est; S.estacao = S.estacao === k ? null : k;
    sazonalidade(); escreverURL(); document.querySelector(`[data-est="${k}"]`).focus();
  });
  $('f-reta').addEventListener('change', e => { alternarReta(e.target.checked); anunciar(S.reta ? 'Reta de Theil-Sen visível.' : 'Reta de Theil-Sen escondida.'); });
  // ajuda: cursor e foco pelo CSS; o toque precisa do clique, porque nem todo navegador foca botões
  const fecharAjudas = menos => document.querySelectorAll('.ajuda.aberta').forEach(b => { if (b !== menos) b.classList.remove('aberta'); });
  document.addEventListener('click', e => { const b = e.target.closest('.ajuda'); fecharAjudas(b); if (b) b.classList.toggle('aberta'); });
  document.addEventListener('keydown', e => { if (e.key !== 'Escape') return; fecharAjudas(); if (document.activeElement.classList.contains('ajuda')) document.activeElement.blur(); });
  if (window.matchMedia) matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', desenhar);
  acompanharIndice();
  // O zoom interno do ECharts cancela a rolagem mesmo sem Ctrl; sem Ctrl, o gráfico não recebe o evento.
  document.addEventListener('wheel', e => { if (!e.ctrlKey && e.target.closest && e.target.closest('.graf')) e.stopPropagation(); }, {capture: true, passive: true});
  $('f-ini').addEventListener('change', e => { definirPeriodo(e.target.value, S.fim, true); desenhar(); });
  $('f-fim').addEventListener('change', e => { definirPeriodo(S.ini, e.target.value, true); desenhar(); });
  $('f-atalhos').addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (b) { definirPeriodo(+b.dataset.a, +b.dataset.b, true); desenhar(); } });
  $('f-covid').addEventListener('change', e => { S.semCovid = e.target.checked; anunciar(S.semCovid ? 'Análise de sensibilidade sem 2020–2021.' : 'Série completa.'); desenhar(); });
  $('ativos').addEventListener('click', e => {
    if (e.target.id !== 'restaurar') return;
    S.grupos = new Set(ORDEM); S.ini = anoMin(); S.fim = anoMax(); S.semCovid = false; S.zoom = null;
    anunciar('Filtros restaurados.'); desenhar(); $('f-ini').focus();
  });
  $('filtros-resumo').addEventListener('click', () => {
    const f = $('filtros'), aberto = !f.classList.contains('aberto');
    f.classList.toggle('aberto', aberto); $('filtros-resumo').setAttribute('aria-expanded', aberto);
  });
  document.querySelectorAll('[data-escala]').forEach(b => b.addEventListener('click', () => { S.escala = b.dataset.escala; anuais(); montarAcoes(); escreverURL(); }));
  $('f-mapa').addEventListener('click', e => { const b = e.target.closest('[data-m]'); if (b) { S.gMapa = b.dataset.m; mapaCalor(anosSaz()); escreverURL(); } });
  // calendário
  $('ano-ant').addEventListener('click', () => { S.ano--; S.dia = `${S.ano}${S.dia.slice(4)}`; calendario(); escreverURL(); });
  $('ano-prox').addEventListener('click', () => { S.ano++; S.dia = `${S.ano}${S.dia.slice(4)}`; calendario(); escreverURL(); });
  $('mes-ant').addEventListener('click', () => moverMes(-1));
  $('mes-prox').addEventListener('click', () => moverMes(1));
  $('f-dia').addEventListener('change', e => {
    const v = e.target.value; if (!datas.includes(v)) return;
    const a = +v.slice(0, 4); if (a < S.ini || a > S.fim) { anunciar('Data fora do período selecionado.'); e.target.value = S.dia; return; }
    S.dia = v; S.ano = a; calendario(); escreverURL();
  });
  $('f-elevados').addEventListener('change', e => { S.elevados = e.target.checked; anunciar(S.elevados ? 'Mostrando dias com contagem elevada.' : 'Sinalizações escondidas.'); calendario(); escreverURL(); });
  $('mes-grade').addEventListener('click', e => { const b = e.target.closest('[data-dia]'); if (b) { S.dia = b.dataset.dia; S.ano = +S.dia.slice(0, 4); calendario(); escreverURL(); const n = document.querySelector(`#mes-grade [data-dia="${S.dia}"]`); if (n) n.focus(); } });
  $('mes-grade').addEventListener('keydown', e => {
    const passo = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7}[e.key];
    if (passo) { e.preventDefault(); moverDia(passo); }
    if (e.key === 'PageUp') { e.preventDefault(); moverMes(-1); }
    if (e.key === 'PageDown') { e.preventDefault(); moverMes(1); }
  });
  // tabela e cópia
  document.querySelectorAll('[data-nivel]').forEach(b => b.addEventListener('click', () => { S.nivel = b.dataset.nivel; dadosMetodo(); escreverURL(); }));
  $('copiar').addEventListener('click', () => copiar(csvPeriodo(), 'copiado', 'Tabela copiada.'));
  $('copiar-citacao').addEventListener('click', () => copiar($('citacao').textContent, 'citacao-ok', 'Citação copiada.'));
  $('compartilhar').addEventListener('click', () => {
    escreverURL();
    const t = $('compartilhar').querySelector('.txt'), antes = t.textContent;
    const ok = () => { t.textContent = 'Link copiado'; anunciar('Link desta visualização copiado.'); setTimeout(() => { t.textContent = antes; }, 2200); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(location.href).then(ok, () => anunciar('Não deu para copiar o link.'));
  });
  // ações dos gráficos
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-acao]'); if (!b) return;
    const id = b.dataset.alvo, acao = b.dataset.acao;
    if (acao === 'zoom' && graficos[id]) { graficos[id].dispatchAction({type: 'dataZoom', start: 0, end: 100}); if (id === 'g-mensal') S.zoom = null; if (id === 'g-calor-ano' && S.onda != null) escolherOnda(null); anunciar('Zoom restaurado.'); }
    if (acao === 'amplia') ampliar(id, b);
    if (acao === 'png' || acao === 'svg') exportar(id === 'g-ampliado' ? 'g-ampliado' : id, acao);
  });
  const fecharDialogo = () => { const d = $('ampliar'); if (typeof d.close === 'function') d.close(); else { d.removeAttribute('open'); fecharAmpliado(); } };
  $('ampliar-fechar').addEventListener('click', fecharDialogo);
  $('ampliar').addEventListener('close', fecharAmpliado);
  $('ampliar').addEventListener('click', e => { if (e.target === $('ampliar')) fecharDialogo(); });
  $('ampliar').addEventListener('keydown', e => { if (e.key === 'Escape' && typeof $('ampliar').close !== 'function') fecharDialogo(); });
  // tema
  document.querySelectorAll('button[data-tema]').forEach(b => b.addEventListener('click', () => { aplicarTema(b.dataset.tema, true); desenhar(); }));
  if (window.matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (S.tema === 'auto') { aplicarTema('auto'); desenhar(); } });
  let espera;
  addEventListener('resize', () => { clearTimeout(espera); espera = setTimeout(() => { redimensionar(); moverIndicador(); }, 120); });
}

// ── Início ──────────────────────────────────────────────────────────────────
function iniciar() {
  let t = 'auto'; try { t = localStorage.getItem('tema') || 'auto'; } catch (e) { /* sem armazenamento */ }
  aplicarTema(t, false);
  if (document.startViewTransition) document.documentElement.classList.add('vt');
  fetch('dados.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(j => {
    if (j.versao_esquema !== 5) throw new Error('dados.json de versão inesperada');
    D = j;
    datas = Calc.datas(D.inicio, D.series.corrigida.diario.resp.length);
    S.ini = anoMin(); S.fim = anoMax(); S.ano = anoMax();
    lerURL();
    cabecalho();
    ligarEventos();
    mostrarAba(S.aba, false);
    setTimeout(() => { carregando = false; }, MOV.inicial + 100);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { moverIndicador(); redimensionar(); });
  }).catch(err => {
    $('kpis').innerHTML = `<div class="aviso">Não foi possível ler dados.json (${esc(err.message)}). Abra a página por um servidor, como o GitHub Pages ou <code>python -m http.server -d docs</code>, e não direto do arquivo.</div>`;
    SECOES.forEach(id => $(id).classList.toggle('ativa', id === 'visao-geral'));
  });
}
window.Painel = {estado: S, irPara, exportar, opcaoParaExportar, perfilPeriodo: (g, anos, z) => perfilPeriodo(g, anos, z), dados: () => D};
iniciar();
})();
