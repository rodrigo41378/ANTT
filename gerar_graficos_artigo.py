# -*- coding: utf-8 -*-
"""Gera as figuras do artigo em PNG (300 dpi) na pasta 'figuras'.

Execução:  python gerar_graficos_artigo.py
"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')

import modelo_logistico as m
import graficos as g

SAIDA = m.BASE_DIR / 'figuras'


def main():
    SAIDA.mkdir(exist_ok=True)
    d = m.load_data()
    base = m.cenario_base_padrao(d['preco_nacional'])
    figuras = {
        'figura1_degraus_carga_custo.png': g.fig_degraus_carga(base),
        'figura2_sensibilidade.png': g.fig_sensibilidade(base),
        'figura3_propagacao.png': g.fig_propagacao(base),
        'figura4_custo_por_uf.png': g.fig_custo_uf(base, d['preco_uf'], d['preco_nacional']),
        'figura5_resultado_carga.png': g.fig_lucro_carga(base),
        'figura6_sensibilidade_resultado.png': g.fig_sensibilidade(base, indicador='lucro'),
    }
    # Versões sem título, para o artigo (no padrão ABNT o título vai na legenda "Figura N –")
    sem = SAIDA / 'sem_titulo'
    sem.mkdir(exist_ok=True)
    sem_titulo = {
        'figura1_degraus_carga_custo.png': g.fig_degraus_carga(base, titulo=False),
        'figura2_sensibilidade.png': g.fig_sensibilidade(base, titulo=False),
        'figura3_propagacao.png': g.fig_propagacao(base, titulo=False),
        'figura4_custo_por_uf.png': g.fig_custo_uf(base, d['preco_uf'], d['preco_nacional'], titulo=False),
        'figura5_resultado_carga.png': g.fig_lucro_carga(base, titulo=False),
        'figura6_sensibilidade_resultado.png': g.fig_sensibilidade(base, titulo=False, indicador='lucro'),
    }
    for pasta, figs in [(SAIDA, figuras), (sem, sem_titulo)]:
        for nome, fig in figs.items():
            fig.savefig(pasta / nome, dpi=300, bbox_inches='tight', facecolor='white')
            print('Salvo:', pasta / nome)
    sens = m.sensibilidade(base, (-10, -1, 1, 10))
    sens.to_csv(SAIDA / 'tabela_sensibilidade.csv', index=False, sep=';', decimal=',', encoding='utf-8-sig')
    print('Salvo:', SAIDA / 'tabela_sensibilidade.csv')


if __name__ == '__main__':
    main()
