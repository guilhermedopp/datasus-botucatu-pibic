/* Contas simples feitas na página (somas e médias de um período), separadas do desenho para
   poderem ser testadas em Node (testes/teste_pagina.js) contra o Python. As estatísticas
   (Mann-Kendall, Theil-Sen, intervalos, Poisson) vêm prontas de dados.json. */
(function (raiz, fabrica) {
  if (typeof module === 'object' && module.exports) module.exports = fabrica();
  else raiz.Calc = fabrica();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const DIA = 864e5;

  /** Lista de datas ISO (AAAA-MM-DD) a partir de `inicio`, uma por posição da série diária. */
  function datas(inicio, n) {
    const t0 = Date.parse(inicio + 'T00:00:00Z');
    const out = new Array(n);
    for (let i = 0; i < n; i++) out[i] = new Date(t0 + i * DIA).toISOString().slice(0, 10);
    return out;
  }

  /** Índices [primeiro, último] dos dias entre os anos a0 e a1 (inclusive). */
  function faixaDeIndices(ds, a0, a1) {
    let i0 = -1, i1 = -1;
    for (let i = 0; i < ds.length; i++) {
      const a = +ds[i].slice(0, 4);
      if (a >= a0 && a <= a1) { if (i0 < 0) i0 = i; i1 = i; }
    }
    return [i0, i1];
  }

  /** Soma da série diária entre os anos a0 e a1, opcionalmente excluindo anos. */
  function total(serie, ds, a0, a1, excluir) {
    const ex = new Set(excluir || []);
    let s = 0;
    for (let i = 0; i < ds.length; i++) {
      const a = +ds[i].slice(0, 4);
      if (a >= a0 && a <= a1 && !ex.has(a)) s += serie[i];
    }
    return s;
  }

  /** Número de dias entre os anos a0 e a1 (menos os excluídos). */
  function dias(ds, a0, a1, excluir) {
    const ex = new Set(excluir || []);
    let n = 0;
    for (let i = 0; i < ds.length; i++) {
      const a = +ds[i].slice(0, 4);
      if (a >= a0 && a <= a1 && !ex.has(a)) n++;
    }
    return n;
  }

  /** Totais por ano: {ano: total}. */
  function totaisAnuais(serie, ds) {
    const out = {};
    for (let i = 0; i < ds.length; i++) {
      const a = +ds[i].slice(0, 4);
      out[a] = (out[a] || 0) + serie[i];
    }
    return out;
  }

  /** Média anual entre a0 e a1. */
  function mediaAnual(serie, ds, a0, a1) {
    const t = totaisAnuais(serie, ds);
    const anos = Object.keys(t).map(Number).filter(a => a >= a0 && a <= a1);
    return anos.reduce((s, a) => s + t[a], 0) / anos.length;
  }

  /** Média diária de cada mês de cada ano: matriz [ano][mes] (internações por dia). */
  function mediasMensais(serie, ds, anos) {
    const soma = {}, n = {};
    for (let i = 0; i < ds.length; i++) {
      const k = ds[i].slice(0, 7);
      soma[k] = (soma[k] || 0) + serie[i];
      n[k] = (n[k] || 0) + 1;
    }
    return anos.map(a => Array.from({length: 12}, (_, m) => {
      const k = `${a}-${String(m + 1).padStart(2, '0')}`;
      return n[k] ? soma[k] / n[k] : null;
    }));
  }

  /** Estação do hemisfério Sul (0 verão, 1 outono, 2 inverno, 3 primavera) de uma data AAAA-MM-DD,
   *  com as datas aproximadas do relatório final: verão 21/12–19/03, outono 20/03–20/06,
   *  inverno 21/06–21/09, primavera 22/09–20/12. O verão de um ano civil reúne 01/01–19/03 e 21/12–31/12. */
  function estacao(iso) {
    const md = +iso.slice(5, 7) * 100 + +iso.slice(8, 10);
    return md < 320 || md >= 1221 ? 0 : md < 621 ? 1 : md < 922 ? 2 : 3;
  }

  /** Média diária de cada estação de cada ano civil: matriz [ano][estacao]. */
  function mediasEstacoes(serie, ds, anos) {
    const soma = {}, n = {};
    for (let i = 0; i < ds.length; i++) {
      const k = ds[i].slice(0, 4) + '-' + estacao(ds[i]);
      soma[k] = (soma[k] || 0) + serie[i];
      n[k] = (n[k] || 0) + 1;
    }
    return anos.map(a => [0, 1, 2, 3].map(e => n[a + '-' + e] ? soma[a + '-' + e] / n[a + '-' + e] : null));
  }

  /** Índices dos dias de um mês (AAAA-MM). */
  function diasDoMes(ds, aaaamm) {
    const out = [];
    for (let i = 0; i < ds.length; i++) if (ds[i].startsWith(aaaamm)) out.push(i);
    return out;
  }

  /** Meses (índices em `meses`) dentro do intervalo de anos. */
  function mesesNoPeriodo(meses, a0, a1) {
    const out = [];
    meses.forEach((m, i) => { const a = +m.slice(0, 4); if (a >= a0 && a <= a1) out.push(i); });
    return out;
  }

  /** Valida e corrige um intervalo de anos para ficar dentro de [min, max] com a0 <= a1. */
  function intervaloValido(a0, a1, min, max) {
    a0 = Math.min(Math.max(+a0 || min, min), max);
    a1 = Math.min(Math.max(+a1 || max, min), max);
    if (a0 > a1) [a0, a1] = [a1, a0];
    return [a0, a1];
  }

  return {datas, faixaDeIndices, total, dias, totaisAnuais, mediaAnual, mediasMensais, estacao, mediasEstacoes,
          diasDoMes, mesesNoPeriodo, intervaloValido};
});
