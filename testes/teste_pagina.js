/* Teste funcional do painel (docs/index.html) sem navegador, com jsdom.
   Abre a página, percorre as cinco abas, muda filtros e confere que não há erro no console e
   que os números exibidos batem com dados.json.

   Precisa de jsdom e echarts (não são dependências do painel publicado):
     npm install jsdom@24 echarts@5.5.1   (em qualquer pasta; informe-a em NODE_PATH)
     NODE_PATH=<pasta>/node_modules node testes/teste_pagina.js
*/
'use strict';
const fs = require('fs');
const path = require('path');
const {JSDOM, VirtualConsole} = require('jsdom');

const DOCS = path.join(__dirname, '..', 'docs');
const ECHARTS = require.resolve('echarts/dist/echarts.min.js');
const erros = [];
const espera = ms => new Promise(r => setTimeout(r, ms));
const ok = (cond, msg) => { if (!cond) { erros.push(msg); console.log('FALHOU: ' + msg); } };

async function abrir(largura = 1366, hash = '') {
  const vc = new VirtualConsole();
  vc.on('error', e => erros.push('console.error: ' + e));
  vc.on('jsdomError', e => { if (!/Not implemented|Could not parse CSS/.test(e.message)) erros.push('jsdom: ' + e.message); });
  let html = fs.readFileSync(path.join(DOCS, 'index.html'), 'utf8');
  const scripts = [];
  html = html.replace(/<script src="([^"]+)"><\/script>/g, (m, src) => {
    scripts.push(src);
    return `<script>${fs.readFileSync(/echarts/.test(src) && /^https?:/.test(src) ? ECHARTS : path.join(DOCS, src), 'utf8').replace(/<\/script>/g, '<\\/script>')}</script>`;
  });
  const dom = new JSDOM(html, {runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
    url: 'https://exemplo.test/painel/' + hash,
    beforeParse(w) {
      w.fetch = async url => {
        const f = path.join(DOCS, String(url).replace(/^https:\/\/exemplo.test\/painel\//, '').split('?')[0]);
        if (!fs.existsSync(f)) return {ok: false, status: 404};
        const t = fs.readFileSync(f, 'utf8');
        return {ok: true, status: 200, json: async () => JSON.parse(t), text: async () => t};
      };
      w.matchMedia = q => ({matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}});
      w.innerWidth = largura;
      w.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
      w.HTMLElement.prototype.scrollIntoView = function () {};
      w.scrollTo = () => {};
      Object.defineProperty(w.HTMLElement.prototype, 'clientWidth', {get() { return largura; }});
      Object.defineProperty(w.HTMLElement.prototype, 'clientHeight', {get() { return 300; }});
      w.navigator.clipboard = {writeText: async () => {}};
    }});
  await espera(400);
  return dom;
}

const txt = (d, sel) => (d.window.document.querySelector(sel) || {}).textContent || '';
const clicar = (d, el) => el.dispatchEvent(new d.window.MouseEvent('click', {bubbles: true}));
const mudar = (d, el, v) => { if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new d.window.Event('change', {bubbles: true})); };

(async () => {
  const J = JSON.parse(fs.readFileSync(path.join(DOCS, 'dados.json'), 'utf8'));
  const tot = g => J.series.corrigida.diario[g].reduce((a, b) => a + b, 0);
  const d = await abrir();
  const doc = d.window.document;
  const kpis = txt(d, '#kpis');
  const fmt = n => n.toLocaleString('pt-BR');
  ok(kpis.includes(fmt(tot('resp'))) && kpis.includes(fmt(tot('cardio'))) && kpis.includes(String(tot('diarreicas'))), 'cartões mostram os totais da série corrigida');
  ok(kpis.includes('IC 95%'), 'cartões mostram o intervalo da tendência');
  ok(/1\.\d{3} por ano/.test(txt(d, '#resultado')) && !/sempre/.test(txt(d, '#resultado')), 'resultado principal descritivo, sem "sempre"');
  ok(txt(d, 'h1') === 'Internações hospitalares em Botucatu/SP', 'título principal');
  ok(txt(d, '#cmp-numeros').includes('3,1%') && txt(d, '#cmp-numeros').includes('10,0%'), 'comparação entre extratores: 3,1% e 10,0%');
  for (const h of ['calendario', 'sazonalidade', 'tendencias', 'dados', 'visao-geral']) {
    d.window.location.hash = h;
    await espera(250);
    ok(doc.getElementById(h).classList.contains('ativa'), 'aba ' + h + ' ativa');
  }
  // filtros
  mudar(d, doc.getElementById('f-ini'), '2016'); mudar(d, doc.getElementById('f-fim'), '2018'); await espera(100);
  ok(txt(d, '#kpis').includes('2016–2018'), 'cartões informam o período filtrado');
  mudar(d, doc.getElementById('f-serie'), 'original'); await espera(100);
  ok(txt(d, '#aviso').includes('Série original'), 'seletor de série funciona');
  mudar(d, doc.getElementById('f-covid'), true); await espera(100);
  ok(txt(d, '#kpis').includes('sem 2020–2021'), 'sensibilidade sem 2020–2021 identificada');
  d.window.location.hash = 'tendencias'; await espera(250);
  ok(txt(d, '#t-comp').includes('complementares') && txt(d, '#t-sens').includes('Sem 2025'), 'tendências separam principal, complementar e sensibilidade');
  ok(!doc.querySelector('#tendencias .sig'), 'sem destaque de significância por cor');
  mudar(d, doc.getElementById('f-serie'), 'corrigida'); mudar(d, doc.getElementById('f-covid'), false);
  d.window.location.hash = 'calendario'; await espera(250);
  ok(!txt(d, '#g-cal').includes('contagem elevada'), 'dias com contagem elevada desligados por padrão');
  mudar(d, doc.getElementById('f-elevados'), true); await espera(150);
  ok(txt(d, '#g-cal').includes('contagem elevada'), 'controle liga as sinalizações');
  // grupos: tirar e repor
  d.window.location.hash = 'visao-geral'; await espera(200);
  clicar(d, doc.querySelector('#f-grupos [data-g="cardio"]')); await espera(100);
  ok(!txt(d, '#kpis').includes('Cardiovasculares'), 'desmarcar doença tira o cartão');
  clicar(d, doc.querySelector('#f-grupos [data-g="cardio"]')); await espera(100);
  d.window.location.hash = 'dados'; await espera(300);
  ok(doc.querySelectorAll('#lista-exportacoes a').length >= 7, 'lista de exportações');
  ok(doc.querySelector('#fluxo svg') !== null, 'fluxograma carregado');
  d.window.close();

  // celular
  const m = await abrir(390, '#calendario');
  ok(m.window.document.getElementById('calendario').classList.contains('ativa'), 'celular: abre direto no calendário pelo endereço');
  m.window.close();

  if (erros.length) { console.log('\n' + erros.length + ' problema(s):\n' + erros.join('\n')); process.exit(1); }
  console.log('Página: todos os testes passaram.');
})().catch(e => { console.error(e); process.exit(1); });
