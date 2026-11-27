# -*- coding: utf-8 -*-
"""Gráficos de impacto do simulador.

Cada função recebe os dados e devolve uma matplotlib.figure.Figure. As mesmas
funções são usadas pela interface (aba "Análise de impacto") e pelo script
gerar_graficos_artigo.py, que salva as figuras em PNG para o artigo.
"""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

import modelo_logistico as m

# Paleta: azul para a série principal, laranja para a segunda, cinza para referência.
AZUL = '#2a78d6'
LARANJA = '#eb6834'
CINZA = '#8a8984'
TEXTO = '#1f1f1e'
TEXTO2 = '#52514e'
GRADE = '#e6e5e1'

RC = {
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'axes.titlesize': 11, 'axes.labelsize': 9,
    'axes.edgecolor': CINZA, 'axes.labelcolor': TEXTO2,
    'xtick.color': TEXTO2, 'ytick.color': TEXTO2,
    'axes.spines.top': False, 'axes.spines.right': False,
    'figure.facecolor': 'white', 'axes.facecolor': 'white',
}


def _fmt_rs(x, _=None):
    return 'R$ ' + f'{x:,.0f}'.replace(',', '.')


def _fmt_pct(x, _=None):
    return f'{x:+.0f}%'.replace('+0%', '0%')


def _estilo(ax, grade='y'):
    ax.grid(axis=grade, color=GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _titulo(fig, titulo, subtitulo=None):
    fig.suptitle(titulo, x=0.01, ha='left', fontsize=11, fontweight='bold', color=TEXTO)
    if subtitulo:
        fig.text(0.01, 0.905, subtitulo, ha='left', fontsize=8.5, color=TEXTO2)


def fig_degraus_carga(base, inicio=None, fim=None, titulo=True):
    """Custo x carga: degraus do arredondamento comparados à proporcionalidade."""
    import matplotlib
    with matplotlib.rc_context(RC):
        cap = base['capacidade']
        inicio = inicio if inicio is not None else max(cap * 0.2, base['carga'] - 2.5 * cap)
        fim = fim if fim is not None else base['carga'] + 3 * cap
        df = m.curva(base, 'carga', inicio, fim, passos=800)
        r0 = m.simulate(**base)
        custo_viagem = r0['custo'] / r0['viagens']
        proporcional = df['carga'] / cap * custo_viagem

        fig = Figure(figsize=(7.2, 3.8), dpi=100)
        ax = fig.add_subplot(111)
        ax.plot(df['carga'], proporcional, color=CINZA, linewidth=1.5, linestyle=(0, (4, 3)),
                label='Se o custo fosse proporcional à carga')
        ax.step(df['carga'], df['custo'], where='post', color=AZUL, linewidth=2,
                label='Custo calculado pelo modelo (viagens inteiras)')
        # destaque: base e base + 1%
        c1 = base['carga'] * 1.01
        r1 = m.simulate(**{**base, 'carga': c1})
        for x, r, txt, dy in [(base['carga'], r0, f"{m.number(base['carga'], 0)} t → {r0['viagens']} viagens\n{m.brl(r0['custo'])}", -38),
                              (c1, r1, f"{m.number(c1, 0)} t (+1%) → {r1['viagens']} viagens\n{m.brl(r1['custo'])} (+{(r1['custo']/r0['custo']-1)*100:.0f}%)", 22)]:
            ax.plot([x], [r['custo']], 'o', markersize=7, color=AZUL, markeredgecolor='white', markeredgewidth=1.5, zorder=5)
            ax.annotate(txt, (x, r['custo']), xytext=(10, dy), textcoords='offset points', fontsize=8,
                        color=TEXTO, arrowprops=dict(arrowstyle='-', color=CINZA, lw=0.8))
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_rs))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:.0f} t'))
        ax.set_xlabel('Carga total transportada')
        ax.set_ylabel('Custo com combustível')
        _estilo(ax, 'both')
        ax.legend(loc='upper left', frameon=False, fontsize=8)
        if titulo:
            _titulo(fig, 'Pequenas variações na carga geram saltos no custo',
                    f"Capacidade de {m.number(cap, 0)} t por caminhão, {m.number(base['distancia'], 0)} km por viagem, "
                    f"{m.number(base['consumo'], 1)} km/L, diesel a {m.brl(base['preco'])}/L")
            fig.tight_layout(rect=(0, 0, 1, 0.9))
        else:
            fig.tight_layout()
        return fig


def fig_sensibilidade(base, titulo=True, indicador='custo'):
    """Variação do custo (ou do resultado) quando cada parâmetro muda -10% e +10%."""
    import matplotlib
    with matplotlib.rc_context(RC):
        if indicador == 'custo':
            base = {k: v for k, v in base.items() if k in m.PARAMETROS}
        df = m.sensibilidade(base, (-10, 10))
        df['var_custo_%'] = df[f'var_{indicador}_%']
        ordem = list(dict.fromkeys(df['parametro']))[::-1]
        y = np.arange(len(ordem))
        h = 0.36
        fig = Figure(figsize=(7.2, 3.0 + 0.32 * len(ordem)), dpi=100)
        ax = fig.add_subplot(111)
        for i, (v, cor, lab) in enumerate([(-10, AZUL, 'Parâmetro −10%'), (10, LARANJA, 'Parâmetro +10%')]):
            vals = [df[(df.parametro == p) & (df['variacao_entrada_%'] == v)]['var_custo_%'].iloc[0] for p in ordem]
            pos = y + (h / 2 + 0.02 if i == 0 else -h / 2 - 0.02)
            ax.barh(pos, vals, height=h, color=cor, label=lab)
            for yy, val in zip(pos, vals):
                off = 0.6 if val >= 0 else -0.6
                ax.text(val + off if abs(val) > 0.05 else 0.6, yy, (f'{val:+.1f}%'.replace('.', ',') if abs(val) > 0.05 else '0%'),
                        va='center', ha='left' if val >= 0 else 'right', fontsize=8, color=TEXTO)
        ax.axvline(0, color=CINZA, linewidth=1)
        ax.set_yticks(y)
        ax.set_yticklabels([m.NOMES[p] for p in ordem])
        lim = max(abs(df['var_custo_%'].min()), abs(df['var_custo_%'].max())) * 1.3
        ax.set_xlim(-lim, lim)
        ax.xaxis.set_major_formatter(FuncFormatter(_fmt_pct))
        ax.set_xlabel(('Variação do custo com combustível' if indicador == 'custo' else
                       'Variação do resultado operacional') + ' em relação ao cenário-base')
        _estilo(ax, 'x')
        ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=8)
        if titulo and indicador == 'custo':
            _titulo(fig, 'Efeito de uma variação de ±10% em cada parâmetro sobre o custo',
                    'Carga e capacidade produzem efeitos assimétricos por causa do número inteiro de viagens')
        elif titulo:
            _titulo(fig, 'Efeito de uma variação de ±10% em cada parâmetro sobre o resultado',
                    'O resultado é mais sensível que o custo: uma variação de 10% nos custos move o resultado em mais de 10%')
            fig.tight_layout(rect=(0, 0, 1, 0.9))
        else:
            fig.tight_layout()
        return fig


def fig_propagacao(base, cenarios=None, titulo=True):
    """Small multiples: até onde cada alteração se propaga na cadeia de cálculos."""
    import matplotlib
    if cenarios is None:
        cenarios = [('Carga +1%', 'carga', 1.01), ('Capacidade −10%', 'capacidade', 0.90),
                    ('Consumo +10%', 'consumo', 1.10), ('Preço do diesel +10%', 'preco', 1.10)]
    with matplotlib.rc_context(RC):
        r0 = m.simulate(**base)
        dados = []
        for nome, p, f in cenarios:
            r = m.simulate(**{**base, p: base[p] * f})
            dados.append((nome, m.variacao_percentual(r, r0)))
        todos = [v for _, var in dados for v in var.values()]
        lo, hi = min(0, min(todos)) * 1.35 - 2, max(todos) * 1.25 + 2
        rotulos = ['Viagens', 'Distância\ntotal', 'Combustível', 'Custo']
        fig = Figure(figsize=(7.2, 5.8), dpi=100)
        axes = fig.subplots(2, 2, sharey=True).ravel()
        for ax, (nome, var) in zip(axes, dados):
            vals = [var[k] for k in m.INDICADORES]
            cores = [AZUL if abs(v) > 1e-9 else GRADE for v in vals]
            bars = ax.bar(range(4), [v if abs(v) > 1e-9 else 0 for v in vals], width=0.62, color=cores)
            for b, v in zip(bars, vals):
                txt = '0%' if abs(v) < 1e-9 else f'{v:+.1f}%'.replace('.', ',')
                ax.text(b.get_x() + b.get_width() / 2, (v if v > 0 else 0) + 0.8 if v >= 0 else v - 0.8, txt,
                        ha='center', va='bottom' if v >= 0 else 'top', fontsize=7.5, color=TEXTO)
            ax.axhline(0, color=CINZA, linewidth=1)
            ax.set_xticks(range(4))
            ax.set_xticklabels(rotulos, fontsize=8)
            ax.set_title(nome, fontsize=9, color=TEXTO, pad=6)
            ax.set_ylim(lo, hi)
            _estilo(ax, 'y')
        for ax in axes:
            ax.yaxis.set_major_formatter(FuncFormatter(_fmt_pct))
            ax.tick_params(labelleft=True)
        if titulo:
            _titulo(fig, 'Até onde cada alteração se propaga',
                    'Variação de cada indicador em relação ao cenário-base (0% = indicador não afetado)')
            fig.tight_layout(rect=(0, 0, 1, 0.9), h_pad=2.5)
        else:
            fig.tight_layout()
        return fig


def fig_custo_uf(base, preco_uf, preco_nacional, titulo=True):
    """Custo da mesma operação com o preço médio do diesel de cada UF."""
    import matplotlib
    with matplotlib.rc_context(RC):
        df = m.custo_por_uf(base, preco_uf)
        custo_nac = m.simulate(**{**base, 'preco': preco_nacional})['custo']
        fig = Figure(figsize=(7.2, 5.6), dpi=100)
        ax = fig.add_subplot(111)
        bars = ax.barh(df['UF'], df['custo'], height=0.66, color=AZUL)
        ax.axvline(custo_nac, color=LARANJA, linewidth=1.5, linestyle=(0, (4, 3)))
        ax.text(custo_nac, len(df) - 0.1, f' Média nacional: {m.brl(custo_nac)}', color=TEXTO, fontsize=8, va='bottom')
        idx = [0, len(df) - 1]
        for i in idx:
            b = bars[i]
            ax.text(b.get_width() + custo_nac * 0.005, b.get_y() + b.get_height() / 2,
                    (f" {m.brl(df['custo'][i])}  (diesel a {m.brl(df['preco'][i])}/L)").replace('$', r'\$'), va='center', fontsize=8, color=TEXTO)
        lo = df['custo'].min() * 0.9
        ax.set_xlim(lo, df['custo'].max() * 1.12)
        ax.xaxis.set_major_formatter(FuncFormatter(_fmt_rs))
        ax.set_xlabel('Custo com combustível da operação-base (eixo iniciado em ' + m.brl(lo) + ')')
        ax.tick_params(axis='y', labelsize=7.5)
        _estilo(ax, 'x')
        dif = df['custo'].max() - df['custo'].min()
        if titulo:
            _titulo(fig, 'A mesma operação custa até ' + m.brl(dif) + ' a mais conforme o estado',
                    f"Diferença de {(df['custo'].max()/df['custo'].min()-1)*100:.0f}% entre a UF mais cara e a mais barata (preço médio do Diesel S10, ANP)".replace('.', ','))
            fig.tight_layout(rect=(0, 0, 1, 0.92))
        else:
            fig.tight_layout()
        return fig


def fig_comparacao(base, atual):
    """Cenário-base x cenário atual: variação percentual de cada indicador."""
    import matplotlib
    with matplotlib.rc_context(RC):
        r0, r1 = m.simulate(**base), m.simulate(**atual)
        var = m.variacao_percentual(r1, r0)
        keys = m.INDICADORES + (['receita', 'custo_total', 'lucro'] if 'lucro' in var else [])
        nomes = {'viagens': 'Viagens', 'distancia_total': 'Distância\ntotal', 'litros': 'Combustível',
                 'custo': 'Custo\ncombustível', 'receita': 'Receita', 'custo_total': 'Custo\ntotal',
                 'lucro': 'Resultado'}
        vals = [0.0 if np.isnan(var[k]) else var[k] for k in keys]
        fig = Figure(figsize=(7.4, 3.0), dpi=100)
        ax = fig.add_subplot(111)
        cores = [AZUL if v > 1e-9 else (LARANJA if v < -1e-9 else GRADE) for v in vals]
        bars = ax.bar([nomes[k] for k in keys], vals, width=0.5, color=cores)
        ax.tick_params(axis='x', labelsize=8)
        span = max(5, max(abs(v) for v in vals))
        for b, v in zip(bars, vals):
            txt = '0%' if abs(v) < 1e-9 else f'{v:+.1f}%'.replace('.', ',')
            ax.text(b.get_x() + b.get_width() / 2, v + (span * 0.04 if v >= 0 else -span * 0.04), txt,
                    ha='center', va='bottom' if v >= 0 else 'top', fontsize=9, fontweight='bold', color=TEXTO)
        ax.axhline(0, color=CINZA, linewidth=1)
        ax.set_ylim(-span * 1.35 if min(vals) < 0 else -span * 0.15, span * 1.35 if max(vals) > 0 else span * 0.15)
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_pct))
        ax.set_ylabel('Variação vs. cenário-base')
        _estilo(ax, 'y')
        fig.tight_layout()
        return fig


def fig_lucro_carga(base, inicio=None, fim=None, titulo=True):
    """Resultado operacional x carga: o 'dente de serra' das viagens parcialmente ocupadas."""
    import matplotlib
    if not base.get('frete'):
        raise ValueError('Informe o frete para calcular o resultado.')
    with matplotlib.rc_context(RC):
        cap = base['capacidade']
        inicio = inicio if inicio is not None else max(cap * 0.5, base['carga'] - 2.5 * cap)
        fim = fim if fim is not None else base['carga'] + 3 * cap
        df = m.curva(base, 'carga', inicio, fim, passos=1200)
        fig = Figure(figsize=(7.2, 3.9), dpi=100)
        ax = fig.add_subplot(111)
        ax.axhline(0, color=CINZA, linewidth=1)
        ax.plot(df['carga'], df['lucro'], color=AZUL, linewidth=2, label='Resultado operacional')
        r0 = m.simulate(**base)
        c1 = base['carga'] * 1.01
        r1 = m.simulate(**{**base, 'carga': c1})
        for x, r, txt, dy in [
            (base['carga'], r0, f"{m.number(base['carga'], 0)} t ({r0['viagens']} viagens cheias)\nresultado {m.brl(r0['lucro'])}", 18),
            (c1, r1, f"{m.number(c1, 0)} t (+1%): {r1['viagens']} viagens\nresultado {m.brl(r1['lucro'])} "
                     f"({m.number((r1['lucro'] / r0['lucro'] - 1) * 100, 1)}%)", -46)]:
            ax.plot([x], [r['lucro']], 'o', markersize=7, color=AZUL, markeredgecolor='white', markeredgewidth=1.5, zorder=5)
            ax.annotate(txt.replace('$', r'\$'), (x, r['lucro']), xytext=(12, dy), textcoords='offset points', fontsize=8,
                        color=TEXTO, arrowprops=dict(arrowstyle='-', color=CINZA, lw=0.8))
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_rs))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:.0f} t'))
        ax.set_xlabel('Carga total transportada')
        ax.set_ylabel('Receita − custo')
        lo, hi = df['lucro'].min(), df['lucro'].max()
        ax.set_ylim(min(0, lo) - (hi - min(0, lo)) * 0.08, hi * 1.12)
        _estilo(ax, 'both')
        if titulo:
            _titulo(fig, 'Transportar mais nem sempre significa ganhar mais',
                    f"Frete de {m.brl(base['frete'])}/t; cada viagem extra parcialmente ocupada derruba o resultado".replace('$', r'\$'))
            fig.tight_layout(rect=(0, 0, 1, 0.9))
        else:
            fig.tight_layout()
        return fig
