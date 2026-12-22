/* Teste funcional do painel (docs/index.html) sem navegador, com jsdom.
   Abre a página, percorre as seis abas, usa filtros, calendário, ampliação e exportação SVG,
   confere que não há erro no console e que os números exibidos e as contas feitas na página
   (calculos.js e perfil sazonal) batem com dados.json e com as exportações do Python.

   Precisa de jsdom e echarts (não são dependências do painel publicado):
     npm install --prefix /tmp/ferramentas jsdom@24 echarts@5.5.1
     NODE_PATH=/tmp/ferramentas/node_modules node testes/teste_pagina.js
*/
'use strict';
const fs = require('fs');
const path = require('path');
const {JSDOM, VirtualConsole} = require('jsdom');

const DOCS = path.join(__dirname, '..', 'docs');
const erros = [];
let passou = 0;
const espera = ms => new Promise(r => setTimeout(r, ms));
const ok = (cond, msg) => { if (cond) passou++; else { erros.push(msg); console.log('FALHOU: ' + msg); } };

async function abrir(largura = 1366, hash = '', opcoes = {}) {
  const vc = new VirtualConsole();
  vc.on('error', e => erros.push('console.error: ' + e));
  vc.on('warn', e => { if (!/ECharts|\[ECharts\]/.test(String(e))) erros.push('console.warn: ' + e); });
  vc.on('jsdomError', e => { if (!/Not implemented|Could not parse CSS/.test(e.message)) erros.push('jsdom: ' + e.message + (e.detail ? ' ' + (e.detail.stack || e.detail) : '')); });
  let html = fs.readFileSync(path.join(DOCS, 'index.html'), 'utf8');
  html = html.replace(/<script src="([^"]+)"><\/script>/g, (m, src) => {
    const f = path.join(DOCS, src.split('?')[0]);
    return `<script>${fs.readFileSync(f, 'utf8').replace(/<\/script>/gi, '<\\/script>')}</script>`;
  });
  html = html.replace(/<link rel="stylesheet" href="([^"]+)">/, (m, href) => `<style>${fs.readFileSync(path.join(DOCS, href.split('?')[0]), 'utf8')}</style>`);
  const dom = new JSDOM(html, {runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
    url: 'https://exemplo.test/painel/' + hash,
    beforeParse(w) {
      w.fetch = async url => {
        if (opcoes.dados && /dados\.json/.test(String(url))) { const t = fs.readFileSync(opcoes.dados, 'utf8'); return {ok: true, status: 200, json: async () => JSON.parse(t), text: async () => t}; }
        const f = path.join(DOCS, String(url).replace(/^https:\/\/exemplo.test\/painel\//, '').split('?')[0]);
        if (!fs.existsSync(f)) return {ok: false, status: 404};
        const t = fs.readFileSync(f, 'utf8');
        return {ok: true, status: 200, json: async () => JSON.parse(t), text: async () => t};
      };
      w.matchMedia = q => ({matches: /dark/.test(q) ? !!opcoes.escuro : /reduce/.test(q) ? !!opcoes.reduzido : false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}});
      w.innerWidth = largura;
      w.scrollTo = () => {};
      w.HTMLElement.prototype.scrollIntoView = function () {};
      Object.defineProperty(w.HTMLElement.prototype, 'clientWidth', {get() { return largura; }});
      Object.defineProperty(w.HTMLElement.prototype, 'clientHeight', {get() { return 300; }});
      Object.defineProperty(w.HTMLElement.prototype, 'offsetParent', {get() { return this.parentNode; }});
      w.navigator.clipboard = {writeText: async t => { w.__copiado = t; }};
      w.URL.createObjectURL = () => 'blob:x';
    }});
  await espera(500);
  return dom;
}
const txt = (d, sel) => (d.window.document.querySelector(sel) || {}).textContent || '';
const clicar = (d, el) => el.dispatchEvent(new d.window.MouseEvent('click', {bubbles: true}));
const tecla = (d, el, key) => el.dispatchEvent(new d.window.KeyboardEvent('keydown', {key, bubbles: true}));
const mudar = (d, el, v) => { if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new d.window.Event('change', {bubbles: true})); };
const lerCSV = nome => { const [cab, ...l] = fs.readFileSync(path.join(DOCS, 'exportacoes', nome), 'utf8').trim().split('\n'); const c = cab.split(','); return l.map(x => Object.fromEntries(x.split(',').map((v, k) => [c[k], v]))); };

(async () => {
  const J = JSON.parse(fs.readFileSync(path.join(DOCS, 'dados.json'), 'utf8'));
  const Calc = require(path.join(DOCS, 'assets', 'calculos.js'));
  const datas = Calc.datas(J.inicio, J.series.corrigida.diario.resp.length);
  const fmt = n => n.toLocaleString('pt-BR');
  const tot = g => J.series.corrigida.diario[g].reduce((a, b) => a + b, 0);

  // calculos.js contra o Python
  ok(datas.length === 4018 && datas[0] === '2015-01-01' && datas[4017] === '2025-12-31' && datas.includes('2024-02-29') && !datas.includes('2023-02-29'), 'calculos.datas cobre 2015–2025 com bissextos');
  const anuais = lerCSV('internacoes_anuais.csv');
  const t = Calc.totaisAnuais(J.series.corrigida.diario.resp, datas);
  ok(anuais.every(x => t[+x.ano] === +x.respiratorias), 'calculos.totaisAnuais = internacoes_anuais.csv');
  ok(Calc.total(J.series.corrigida.diario.cardio, datas, 2016, 2024, [2020, 2021]) === anuais.filter(x => x.ano >= 2016 && x.ano <= 2024 && x.ano != 2020 && x.ano != 2021).reduce((s, x) => s + +x.cardiovasculares, 0), 'calculos.total com exclusão de anos');
  ok(JSON.stringify(Calc.intervaloValido(2024, 2016, 2015, 2025)) === '[2016,2024]' && JSON.stringify(Calc.intervaloValido(1990, 2099, 2015, 2025)) === '[2015,2025]', 'calculos.intervaloValido corrige e limita');

  const d = await abrir();
  const w = d.window, doc = w.document;
  // estações: a mesma regra do Python (datas do relatório final, ano civil)
  ok([['2015-03-19', 0], ['2015-03-20', 1], ['2015-06-20', 1], ['2015-06-21', 2], ['2015-09-21', 2], ['2015-09-22', 3], ['2015-12-20', 3], ['2015-12-21', 0], ['2016-01-01', 0]].every(([d, e]) => Calc.estacao(d) === e), 'calculos.estacao segue as datas do relatório');
  // perfil por estação da página = sazonalidade.csv do Python
  const saz = lerCSV('sazonalidade.csv');
  for (const [cen, anos] of [['completa', J.anos], ['sem_2020_2021', J.anos.filter(a => a !== 2020 && a !== 2021)]]) {
    for (const g of ['resp', 'cardio', 'diarreicas']) {
      const p = w.Painel.perfilPeriodo(g, anos), z = w.Painel.perfilPeriodo(g, anos, true);
      const ref = saz.filter(x => x.cenario === cen && x.grupo === g);
      ok(ref.length === 4 && ref.every((x, k) => Math.abs(p.media[k] - x.media_internacoes_dia) < 6e-4 && Math.abs(p.min[k] - x.min_media_anual) < 6e-4 &&
        Math.abs(p.max[k] - x.max_media_anual) < 6e-4 && p.amin[k] === +x.ano_min && p.amax[k] === +x.ano_max &&
        Math.abs(z[k] - x.media_so_dias_com_internacao) < 6e-4), `perfil por estação da página = Python (${cen}, ${g})`);
    }
  }
  // cabeçalho e cartões
  ok(txt(d, 'h1') === 'Internações hospitalares em Botucatu/SP', 'título principal');
  ok(/coleta-2026-12-22/.test(txt(d, '#meta')) && /22\/12\/2026/.test(txt(d, '#meta')), 'cabeçalho com versão e data da coleta');
  ok(/1\.\d{3}/.test(txt(d, '#resultado')) && !/sempre/.test(txt(d, '#resultado')) && /não indica a causa/.test(txt(d, '#resultado')), 'resultado descritivo sem causalidade');
  const kp = txt(d, '#kpis');
  ok(kp.includes(fmt(tot('resp'))) && kp.includes(fmt(tot('cardio'))) && kp.includes(String(tot('diarreicas'))), 'cartões com os totais da série corrigida');
  ok(/IC 95% −28,0 a 99,9/.test(kp), 'cartão das respiratórias com o IC de Theil-Sen');
  ok(doc.querySelectorAll('.kpi[aria-pressed]').length === 3, 'cartões clicáveis com aria-pressed');
  ok(!doc.getElementById('f-serie') && !/original/i.test(txt(d, '#visao-geral')), 'sem seletor de série nem série original na visão geral');
  ok(doc.getElementById('g-mensal').getAttribute('aria-label').startsWith('Gráfico de linhas'), 'gráfico mensal com descrição textual');
  ok(doc.querySelectorAll('#tab-mensal tbody tr').length === 132, 'tabela alternativa do gráfico mensal com 132 meses');
  ok(w.Painel.estado.tema === 'auto', 'tema automático por padrão');
  clicar(d, doc.querySelector('h1')); await espera(50);
  ok(w.Painel.estado.tema === 'auto' && w.localStorage.getItem('tema') === null, 'clicar na página não muda o tema');
  // clique no cartão: só este grupo, depois todos
  clicar(d, doc.querySelector('[data-kpi="cardio"]')); await espera(80);
  ok(w.Painel.estado.grupos.size === 1 && w.Painel.estado.grupos.has('cardio'), 'clique no cartão mostra só o grupo');
  ok(doc.querySelector('#f-grupos [data-g="resp"]').getAttribute('aria-pressed') === 'false', 'filtro de doenças sincronizado com o cartão');
  clicar(d, doc.querySelector('[data-kpi="cardio"]')); await espera(80);
  ok(w.Painel.estado.grupos.size === 3, 'segundo clique volta aos três grupos');
  // nenhum grupo: estado vazio
  ['resp', 'cardio', 'diarreicas'].forEach(g => clicar(d, doc.querySelector(`#f-grupos [data-g="${g}"]`)));
  await espera(80);
  ok(/Nenhuma doença selecionada/.test(txt(d, '#g-anual')), 'estado vazio sem doenças');
  clicar(d, doc.getElementById('restaurar')); await espera(80);
  ok(w.Painel.estado.grupos.size === 3, 'restaurar filtros');
  // período, atalhos, validação e URL
  clicar(d, doc.querySelector('#f-atalhos [data-a="2022"]')); await espera(80);
  ok(w.Painel.estado.ini === 2022 && w.Painel.estado.fim === 2025 && /2022–2025/.test(txt(d, '#ativos')), 'atalho de período e filtros ativos');
  ok(/de=2022/.test(w.location.hash), 'estado do período na URL');
  mudar(d, doc.getElementById('f-ini'), '2015'); mudar(d, doc.getElementById('f-fim'), '2025'); await espera(50);
  mudar(d, doc.getElementById('f-covid'), true); await espera(80);
  ok(/sem 2020–2021/.test(txt(d, '#kpis')) && /sensibilidade/.test(txt(d, '#ativos')), 'sensibilidade identificada nos cartões e filtros');
  // abas
  for (const h of ['calendario', 'sazonalidade', 'tendencias', 'ondas-calor', 'dados', 'visao-geral']) {
    clicar(d, doc.getElementById('aba-' + h)); await espera(150);
    ok(doc.getElementById(h).classList.contains('ativa') && doc.getElementById('aba-' + h).getAttribute('aria-selected') === 'true', 'aba ' + h);
    ok(w.Painel.estado.semCovid === true, 'filtros preservados ao trocar para ' + h);
  }
  mudar(d, doc.getElementById('f-covid'), false); await espera(50);
  tecla(d, doc.getElementById('aba-visao-geral'), 'ArrowRight'); await espera(120);
  ok(w.Painel.estado.aba === 'calendario', 'setas do teclado nas abas');
  // calendário
  ok(!/contagem elevada/.test(txt(d, '#g-cal')), 'contagens elevadas desligadas por padrão');
  mudar(d, doc.getElementById('f-dia'), '2020-03-15'); await espera(120);
  ok(w.Painel.estado.dia === '2020-03-15' && /15 de março de 2020/.test(txt(d, '#dia-titulo')), 'seleção direta de data');
  ok(doc.querySelectorAll('#mes-grade [data-dia]').length === 31, 'grade mensal com 31 dias em março');
  const i = datas.indexOf('2020-03-15');
  ok(txt(d, '#dia-cartoes').includes(String(J.series.corrigida.diario.resp[i])), 'detalhe do dia com o valor do JSON');
  tecla(d, doc.getElementById('mes-grade'), 'ArrowRight'); await espera(80);
  ok(w.Painel.estado.dia === '2020-03-16', 'setas mudam o dia na grade');
  clicar(d, doc.getElementById('mes-prox')); await espera(80);
  ok(w.Painel.estado.dia.startsWith('2020-04'), 'navegação de mês');
  clicar(d, doc.getElementById('ano-ant')); await espera(80);
  ok(w.Painel.estado.ano === 2019, 'navegação de ano');
  mudar(d, doc.getElementById('f-elevados'), true); await espera(100);
  ok(/contagem elevada/.test(txt(d, '#g-cal')), 'controle liga as contagens elevadas');
  ok(/dia=2019-04/.test(w.location.hash) && /elev=1/.test(w.location.hash), 'dia e sinalizações na URL');
  // ampliar e exportar
  const bAmp = doc.querySelector('[data-acao="amplia"][data-alvo^="cal-"]');
  clicar(d, bAmp); await espera(150);
  ok(doc.getElementById('ampliar').hasAttribute('open') && doc.querySelector('#g-ampliado svg'), 'ampliação abre o gráfico');
  clicar(d, doc.getElementById('ampliar-fechar')); await espera(80);
  ok(!doc.getElementById('ampliar').hasAttribute('open') && doc.activeElement === bAmp, 'fechar devolve o foco ao botão');
  let baixou = null;
  w.HTMLAnchorElement.prototype.click = function () { baixou = this.download + ' ' + this.href.slice(0, 30); };
  w.Painel.exportar('cal-resp', 'svg');
  ok(baixou && /botucatu_cal-resp_2015-2025\.svg/.test(baixou), 'exportação SVG com nome identificado');
  const oExp = w.Painel.opcaoParaExportar('cal-resp');
  ok(/coleta-2026-12-22/.test(oExp.graphic[0].style.text) && /SIH\/SUS/.test(oExp.graphic[0].style.text), 'imagem exportada traz fonte e versão');
  // correção do extrator, agora em Dados e método
  clicar(d, doc.getElementById('aba-dados')); await espera(150);
  ok(txt(d, '#cmp-numeros').includes('3,1%') && txt(d, '#cmp-numeros').includes('10,0%'), 'comparação entre extratores em Dados e método: 3,1% e 10,0%');
  // sazonalidade e tendências
  clicar(d, doc.getElementById('aba-sazonalidade')); await espera(150);
  ok(!/esboço/.test(txt(d, '#sazonalidade')) && /não há teste estatístico/.test(txt(d, '#lead-saz')), 'sazonalidade descritiva, sem "esboço"');
  ok(doc.querySelectorAll('#tab-mapa tbody tr').length === 11, 'tabela do mapa de calor');
  ok(/Verão/.test(txt(d, '#tab-mapa')) && /Primavera/.test(txt(d, '#tab-mapa')) && doc.querySelectorAll('#tab-mapa thead th').length === 5, 'mapa de calor por estação');
  ok(/21\/12 a 19\/03/.test(txt(d, '#lead-saz')), 'sazonalidade explica as datas das estações');
  clicar(d, doc.querySelector('#f-estacao [data-est="1"]')); await espera(80);
  ok(w.Painel.estado.estacao === 1 && /est=1/.test(w.location.hash) && /Outono/.test(txt(d, '#res-estacao')) && txt(d, '#res-estacao').includes('4,60'), 'seletor de estação com a média e URL');
  clicar(d, doc.querySelector('#f-estacao [data-est="1"]')); await espera(80);
  ok(w.Painel.estado.estacao === null, 'segundo clique tira o destaque da estação');
  const eixo = w.echarts.getInstanceByDom(doc.getElementById('sz-resp')).getModel().getComponent('yAxis').axis.scale.getExtent();
  ok(eixo[1] >= +saz.find(x => x.cenario === 'completa' && x.grupo === 'resp' && x.estacao === 'Outono').max_media_anual, 'eixo do perfil sazonal cobre o máximo anual');
  clicar(d, doc.querySelector('#f-mapa [data-m="cardio"]')); await espera(80);
  ok(/Cardiovasculares/.test(txt(d, '#info-mapa')), 'troca do grupo do mapa');
  clicar(d, doc.getElementById('aba-tendencias')); await espera(150);
  ok(/Análise principal/.test(txt(d, '#t-mk')) && /sensibilidade do teste anual/.test(txt(d, '#t-comp')) && /Holm/.test(txt(d, '#t-mk')) && /Sem 2025/.test(txt(d, '#t-sens')), 'tendências separam principal, complementar e sensibilidade');
  ok(/0,58/.test(txt(d, '#nota-comp')) && /estreito demais/.test(txt(d, '#nota-comp')), 'ressalva do IC com a autocorrelação');
  ok(!doc.querySelector('#tendencias .sig, #tendencias .positivo, #tendencias .negativo'), 'sem cores de significância');
  ok(/não testa se existe sazonalidade/.test(txt(d, '#tendencias')), 'explica o que o MK sazonal testa');
  mudar(d, doc.getElementById('f-reta'), false); await espera(80);
  ok(w.echarts.getInstanceByDom(doc.getElementById('td-resp')).getOption().legend[0].selected['Theil-Sen'] === false, 'controle esconde a reta de Theil-Sen');
  mudar(d, doc.getElementById('f-reta'), true);
  ok([...doc.querySelectorAll('.ajuda')].length === 12 && [...doc.querySelectorAll('.ajuda')].every(b => doc.getElementById(b.getAttribute('aria-describedby'))), 'explicações ligadas aos botões de ajuda');
  // séries que saem do filtro não ficam no gráfico nem na exportação
  clicar(d, doc.getElementById('aba-visao-geral')); await espera(80);
  clicar(d, doc.querySelector('#f-grupos [data-g="cardio"]')); await espera(80);
  ok(w.Painel.opcaoParaExportar('g-mensal').series.length === 2, 'série escondida sai do gráfico mensal');
  clicar(d, doc.querySelector('#f-grupos [data-g="cardio"]')); await espera(80);
  // ondas de calor (dados.json publicado)
  clicar(d, doc.getElementById('aba-ondas-calor')); await espera(150);
  if (J.calor && J.calor.disponivel) ok(doc.getElementById('calor-kpis') !== null, 'aba de ondas de calor com dados');
  if (J.calor && J.calor.disponivel) {
    const os = J.calor.episodios.filter(e => e.dias >= J.calor.dias_onda), br = x => x.split('-').reverse().join('/');
    clicar(d, doc.querySelector('#t-ondas [data-onda="0"]')); await espera(80);
    ok(txt(d, '#onda-txt').includes(br(os[0].inicio)) && w.Painel.estado.anoCalor === +os[0].inicio.slice(0, 4) && /onda=1/.test(w.location.hash), 'seleção de onda pela tabela');
    clicar(d, doc.getElementById('onda-prox')); await espera(80);
    ok(txt(d, '#onda-txt').includes(br(os[1].inicio)), 'próxima onda');
    clicar(d, doc.getElementById('onda-todas')); await espera(80);
    ok(w.Painel.estado.onda === null && doc.getElementById('onda-todas').hidden, 'voltar ao ano inteiro');
  }
  if (!(J.calor && J.calor.disponivel)) ok(/ainda não foram incluídos/.test(txt(d, '#calor-conteudo')) && /baixar_inmet\.py/.test(txt(d, '#calor-conteudo')), 'aba de ondas de calor explica como gerar os dados');
  // dados e método
  clicar(d, doc.getElementById('aba-dados')); await espera(250);
  ok(doc.querySelectorAll('#lista-exportacoes a').length === 8 + (J.calor && J.calor.disponivel ? 3 : 0), 'exportações listadas');
  ok(doc.querySelector('#fluxo svg') !== null, 'fluxograma carregado');
  clicar(d, doc.getElementById('copiar')); await espera(50);
  ok(/^# Internações SIH\/SUS/.test(w.__copiado || '') && /coleta-2026-12-22/.test(w.__copiado), 'CSV copiado com metadados');
  clicar(d, doc.getElementById('copiar-citacao')); await espera(50);
  ok(/Citação copiada/.test(txt(d, '#citacao-ok')), 'feedback de cópia da citação');
  // tema
  clicar(d, doc.querySelector('[data-tema="escuro"]')); await espera(80);
  ok(doc.documentElement.dataset.tema === 'escuro', 'tema escuro');
  clicar(d, doc.querySelector('[data-tema="claro"]')); await espera(50);
  w.close();

  // celular, endereço com estado e movimento reduzido
  const m = await abrir(390, '#calendario?dia=2018-07-04&g=resp', {reduzido: true, escuro: true});
  const S2 = m.window.Painel.estado;
  ok(S2.aba === 'calendario' && S2.dia === '2018-07-04' && S2.grupos.size === 1, 'estado lido do endereço');
  ok(m.window.document.documentElement.dataset.tema === 'escuro', 'tema automático segue o sistema');
  ok(m.window.document.querySelectorAll('#mes-grade [data-dia]').length === 31, 'grade mensal no celular');
  m.window.close();

  // ondas de calor com temperatura INVENTADA (testes/clima_sintetico.py), se o arquivo for passado
  const sint = process.env.DADOS_SINTETICOS;
  if (sint) {
    const JS = JSON.parse(fs.readFileSync(sint, 'utf8'));
    const f2 = x => x.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    for (const [larg, escuro] of [[1366, false], [390, true]]) {
      const c = await abrir(larg, '#ondas-calor', {dados: sint, escuro});
      const cw = c.window, cd = cw.document;
      await espera(200);
      const C = JS.calor, ondas = C.episodios.filter(e => e.dias >= C.dias_onda);
      ok(cd.getElementById('ondas-calor').classList.contains('ativa'), 'aba de ondas de calor aberta pelo endereço');
      ok(txt(c, '#calor-kpis').includes(String(ondas.length)) && /Estação/.test(txt(c, '#calor-kpis')), 'cartões das ondas de calor');
      ok(cd.querySelector('#g-calor-faixa svg') && cd.querySelector('#g-calor-ano svg') && cd.querySelector('#g-calor-anos svg'), 'gráficos de temperatura desenhados');
      ok(cd.querySelectorAll('#t-ondas tbody tr').length === ondas.length, 'tabela com uma linha por onda');
      ok(cd.querySelectorAll('#g-defas .graf svg').length === 3, 'três gráficos de defasagem');
      const ac = C.modelos.onda.cardiorresp.acumulado;
      ok(txt(c, '#t-defas').includes(f2(ac.rr)), 'RR acumulado igual ao do JSON');
      const a0 = cw.Painel.estado.anoCalor;
      ok(a0 === +ondas[ondas.length - 1].inicio.slice(0, 4), 'ano inicial é o da última onda');
      clicar(c, cd.getElementById('calor-ano-ant')); await espera(80);
      ok(cw.Painel.estado.anoCalor === a0 - 1 && txt(c, '#calor-ano-valor') === String(a0 - 1) && new RegExp('ca=' + (a0 - 1)).test(cw.location.hash), 'navegação de ano das ondas e URL');
      clicar(c, cd.querySelector('#f-expo [data-ex="dia_quente"]')); await espera(80);
      ok(cw.Painel.estado.expo === 'dia_quente' && /ex=dia_quente/.test(cw.location.hash), 'troca da exposição');
      ok(txt(c, '#t-defas').includes(f2(C.modelos.dia_quente.cardiorresp.acumulado.rr)), 'tabela segue a exposição');
      ok(/Limitações/.test(txt(c, '#calor-metodo')) && /umidade/.test(txt(c, '#calor-metodo')), 'limitações da temperatura explicadas');
      const o = cw.Painel.opcaoParaExportar('g-calor-ano');
      ok(/INMET/.test(o.graphic[0].style.text), 'imagem exportada cita o INMET');
      clicar(c, cd.getElementById('aba-dados')); await espera(200);
      ok(cd.querySelectorAll('#lista-exportacoes a').length === 11, 'exportações das ondas de calor listadas');
      cw.close();
    }
  }

  if (erros.length) { console.log(`\n${erros.length} problema(s):\n` + erros.join('\n')); process.exit(1); }
  console.log(`Página: ${passou} verificações passaram.`);
})().catch(e => { console.error(e); process.exit(1); });
