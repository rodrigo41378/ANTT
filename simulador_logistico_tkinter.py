# -*- coding: utf-8 -*-
"""Simulador de Operações Logísticas — interface Tkinter.

Coloque este arquivo na mesma pasta de:
  modelo_logistico.py, graficos.py, 10-diesel-gnv.csv, rntrc-veiculos.csv

Instalação: pip install -r requirements_tkinter.txt
Execução:   python simulador_logistico_tkinter.py
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import pandas as pd
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.ticker import FuncFormatter

import modelo_logistico as m
import graficos as g
from modelo_logistico import brl, number

matplotlib.rcParams.update(g.RC)

BG = '#F3F6FA'
NAVY = '#172B4D'
FONTE = 'Segoe UI'


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Simulador de Operações Logísticas | Análise de Dados')
        self.geometry('1320x850')
        self.minsize(1080, 700)
        self.after(0, self._maximize_window)
        self.configure(bg=BG)
        self.data = m.load_data()
        self.base = m.cenario_base_padrao(self.data['preco_nacional'])
        self.atual = dict(self.base)
        self._style()
        self._build_header()
        self._build_tabs()
        self._refresh_simulation()

    # ------------------------------------------------------------------ janela
    def _maximize_window(self):
        try:
            self.state('zoomed')
        except tk.TclError:
            try:
                self.attributes('-zoomed', True)
            except tk.TclError:
                self.geometry(f'{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0')

    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
        style.configure('TFrame', background=BG)
        style.configure('TLabel', background=BG, foreground='#243247', font=(FONTE, 10))
        style.configure('Section.TLabel', background='white', foreground=NAVY, font=(FONTE, 12, 'bold'))
        style.configure('SectionBg.TLabel', background=BG, foreground=NAVY, font=(FONTE, 12, 'bold'))
        style.configure('TButton', font=(FONTE, 9, 'bold'), padding=(12, 7))
        style.configure('Accent.TButton', background='#176B87', foreground='white')
        style.map('Accent.TButton', background=[('active', '#12566D')])
        style.configure('TNotebook', background=BG, borderwidth=0)
        style.configure('TNotebook.Tab', padding=(18, 10), font=(FONTE, 9, 'bold'))

    def _build_header(self):
        header = tk.Frame(self, bg=NAVY, height=86)
        header.pack(fill='x')
        header.pack_propagate(False)
        left = tk.Frame(header, bg=NAVY)
        left.pack(side='left', fill='y')
        tk.Label(left, text='SIMULADOR DE OPERAÇÕES LOGÍSTICAS', bg=NAVY, fg='white',
                 font=(FONTE, 18, 'bold')).pack(anchor='w', padx=26, pady=(15, 0))
        tk.Label(left, text='Análise das bases ANP e RNTRC/ANTT • Simulação de cenários e propagação de impactos',
                 bg=NAVY, fg='#DCE6F2', font=(FONTE, 9)).pack(anchor='w', padx=27, pady=(2, 0))
        self.status = tk.StringVar(value='Bases carregadas com sucesso')
        tk.Label(header, textvariable=self.status, bg=NAVY, fg='#A9D6C5',
                 font=(FONTE, 9)).pack(side='right', anchor='s', padx=22, pady=(0, 12))

    def _build_tabs(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill='both', expand=True, padx=18, pady=16)
        self.tabs = {}
        for key, txt in [('dash', 'Visão geral'), ('anp', 'Dados ANP'), ('rntrc', 'Dados RNTRC'),
                         ('sim', 'Simulador'), ('impacto', 'Análise de impacto')]:
            f = ttk.Frame(self.nb, padding=12)
            self.nb.add(f, text=txt)
            self.tabs[key] = f
        self._dashboard()
        self._anp_tab()
        self._rntrc_tab()
        self._sim_tab()
        self._impacto_tab()

    # ------------------------------------------------------------------ utilitários
    def _card(self, parent, title, value, note, col):
        frame = tk.Frame(parent, bg='white', highlightbackground='#E3EAF2', highlightthickness=1)
        frame.grid(row=0, column=col, sticky='nsew', padx=6, pady=6)
        tk.Label(frame, text=title.upper(), bg='white', fg='#69788C', font=(FONTE, 8, 'bold')).pack(anchor='w', padx=15, pady=(13, 3))
        tk.Label(frame, text=value, bg='white', fg=NAVY, font=(FONTE, 17, 'bold')).pack(anchor='w', padx=15)
        tk.Label(frame, text=note, bg='white', fg='#8794A5', font=(FONTE, 8)).pack(anchor='w', padx=15, pady=(2, 13))

    def _chart(self, parent, fig, title=None, toolbar=True):
        wrapper = tk.Frame(parent, bg='white')
        wrapper.pack(fill='both', expand=True, padx=8, pady=6)
        if title:
            tk.Label(wrapper, text=title, bg='white', fg=NAVY, font=(FONTE, 10, 'bold')).pack(anchor='w', padx=5, pady=(2, 0))
        canvas = FigureCanvasTkAgg(fig, master=wrapper)
        canvas.draw()
        canvas.get_tk_widget().pack(fill='both', expand=True)
        if toolbar:
            tb = NavigationToolbar2Tk(canvas, wrapper, pack_toolbar=False)
            tb.update()
            tb.pack(side='bottom', fill='x')
        return wrapper

    def _export_csv(self, df, suggested):
        path = filedialog.asksaveasfilename(defaultextension='.csv', initialfile=suggested,
                                            filetypes=[('Arquivo CSV', '*.csv')])
        if path:
            df.to_csv(path, index=False, sep=';', decimal=',', encoding='utf-8-sig')
            messagebox.showinfo('Exportação concluída', f'Arquivo salvo em:\n{path}')

    def _export_png(self, fig, suggested):
        path = filedialog.asksaveasfilename(defaultextension='.png', initialfile=suggested,
                                            filetypes=[('Imagem PNG', '*.png')])
        if path:
            fig.savefig(path, dpi=300, bbox_inches='tight', facecolor='white')
            messagebox.showinfo('Exportação concluída', f'Figura salva em:\n{path}')

    # ------------------------------------------------------------------ abas de dados
    def _dashboard(self):
        d, tab = self.data, self.tabs['dash']
        cards = ttk.Frame(tab)
        cards.pack(fill='x')
        for c in range(4):
            cards.columnconfigure(c, weight=1)
        self._card(cards, 'Preço médio Diesel S10', brl(d['preco_nacional']) + '/L',
                   f"{d['registros_anp']:,} registros válidos".replace(',', '.'), 0)
        self._card(cards, 'Veículos de tração', number(d['qtd_tracao'], 0),
                   'Caminhões e caminhonetes cadastrados no RNTRC', 1)
        self._card(cards, 'Implementos', number(d['qtd_implementos'], 0),
                   'Reboques e semirreboques (não são veículos de tração)', 2)
        self._card(cards, 'Estados cobertos', f"{d['ufs_anp']} / {d['ufs_rntrc']}", 'ANP / RNTRC', 3)
        row = ttk.Frame(tab)
        row.pack(fill='both', expand=True, pady=(12, 0))
        for side, title, fn in [('left', 'Preço médio do Diesel S10 — 10 UFs com maior média', self._fig_preco_top),
                                ('left', 'Veículos de tração por categoria', self._fig_categoria)]:
            box = tk.Frame(row, bg='white', highlightbackground='#E3EAF2', highlightthickness=1)
            box.pack(side=side, fill='both', expand=True, padx=6)
            self._chart(box, fn(), title)
        note = ('Fonte: ANP (preços de revenda, Diesel S10) e RNTRC/ANTT (quantidades agregadas). A média nacional é simples, '
                'sem ponderação por volume vendido. Capacidade do caminhão e consumo são parâmetros do simulador.')
        tk.Label(tab, text=note, bg=BG, fg='#69788C', font=(FONTE, 8), wraplength=1200, justify='left').pack(anchor='w', padx=5, pady=(9, 0))

    def _anp_tab(self):
        tab, d = self.tabs['anp'], self.data
        top = ttk.Frame(tab)
        top.pack(fill='x', pady=(0, 8))
        ttk.Label(top, text='Preço de revenda do Diesel S10', style='SectionBg.TLabel').pack(side='left')
        ttk.Button(top, text='Exportar tabela por UF', command=lambda: self._export_csv(d['preco_uf'], 'preco_diesel_s10_por_uf.csv')).pack(side='right')
        ttk.Label(tab, text=f"Período: {d['periodo_ini']:%d/%m/%Y} a {d['periodo_fim']:%d/%m/%Y}  |  "
                            f"{d['registros_anp']:,} observações válidas".replace(',', '.')).pack(anchor='w', pady=(0, 7))
        split = ttk.Panedwindow(tab, orient='vertical')
        split.pack(fill='both', expand=True)
        f1, f2 = tk.Frame(split, bg='white'), tk.Frame(split, bg='white')
        split.add(f1, weight=3)
        split.add(f2, weight=2)
        self._chart(f1, self._fig_preco_uf(), 'Preço médio do Diesel S10 por unidade da federação')
        self._chart(f2, self._fig_preco_tempo(),
                    f"Evolução diária do preço médio (somente dias com {d['min_registros_dia']} ou mais coletas)")

    def _rntrc_tab(self):
        tab = self.tabs['rntrc']
        top = ttk.Frame(tab)
        top.pack(fill='x', pady=(0, 8))
        ttk.Label(top, text='Perfil da frota registrada (veículos de tração)', style='SectionBg.TLabel').pack(side='left')
        ttk.Button(top, text='Exportar categorias', command=lambda: self._export_csv(self.data['categorias'], 'categorias_veiculos_tracao.csv')).pack(side='right')
        split = ttk.Panedwindow(tab, orient='vertical')
        split.pack(fill='both', expand=True)
        f1, f2 = tk.Frame(split, bg='white'), tk.Frame(split, bg='white')
        split.add(f1, weight=3)
        split.add(f2, weight=2)
        self._chart(f1, self._fig_categoria(), 'Veículos de tração por categoria')
        self._chart(f2, self._fig_uf(), 'Veículos de tração por UF — 10 maiores')
        foot = ('Nota metodológica: a base RNTRC apresenta quantidades agregadas; não informa a capacidade individual de cada '
                'caminhão. Implementos (reboques e semirreboques) foram excluídos destes gráficos.')
        ttk.Label(tab, text=foot, wraplength=1200).pack(anchor='w', pady=(8, 0))

    # ------------------------------------------------------------------ simulador
    def _sim_tab(self):
        tab = self.tabs['sim']
        intro = ttk.Frame(tab)
        intro.pack(fill='x', pady=(0, 12))
        acoes = ttk.Frame(intro)
        acoes.pack(side='right', anchor='n')
        ttk.Button(acoes, text='Calcular cenário', style='Accent.TButton', command=self._refresh_simulation).pack(side='left', padx=3)
        ttk.Button(acoes, text='Definir como cenário-base', command=self._set_base).pack(side='left', padx=3)
        ttk.Button(acoes, text='Restaurar valores iniciais', command=self._reset_sim).pack(side='left', padx=3)
        ttk.Button(acoes, text='Exportar comparação (CSV)', command=self._export_comparacao).pack(side='left', padx=3)
        ttk.Label(intro, text='Comparação de cenários', style='SectionBg.TLabel').pack(anchor='w')
        ttk.Label(intro, text='Altere os parâmetros e clique em Calcular (ou tecle Enter). Os resultados são comparados com o cenário-base.',
                  wraplength=560).pack(anchor='w', pady=(3, 0))
        body = ttk.Frame(tab)
        body.pack(fill='both', expand=True)

        panel = tk.Frame(body, bg='white', highlightbackground='#E3EAF2', highlightthickness=1, width=360)
        panel.pack(side='left', fill='y', padx=(0, 12))
        panel.pack_propagate(False)
        ttk.Label(panel, text='Parâmetros de entrada', style='Section.TLabel').pack(anchor='w', padx=18, pady=(12, 2))
        tk.Label(panel, text='Cenário atual (editável)  •  valor do cenário-base à direita', bg='white', fg='#8794A5',
                 font=(FONTE, 8)).pack(anchor='w', padx=18, pady=(0, 6))
        self.vars, self.base_labels = {}, {}
        for key in m.PARAMETROS + m.PARAMETROS_ECON:
            if key == 'frete':
                tk.Label(panel, text='Análise econômica', bg='white', fg=NAVY, font=(FONTE, 10, 'bold')).pack(anchor='w', padx=18, pady=(8, 0))
            box = tk.Frame(panel, bg='white')
            box.pack(fill='x', padx=18, pady=3)
            tk.Label(box, text=m.NOMES[key], bg='white', fg='#526176', font=(FONTE, 9, 'bold')).pack(anchor='w')
            line = tk.Frame(box, bg='white')
            line.pack(fill='x', pady=(4, 0))
            var = tk.StringVar(value=self._fmt_param(self.base[key]))
            self.vars[key] = var
            entry = ttk.Entry(line, textvariable=var, font=(FONTE, 10), width=14)
            entry.pack(side='left', fill='x', expand=True, ipady=3)
            entry.bind('<Return>', lambda e: self._refresh_simulation())
            lb = tk.StringVar()
            self.base_labels[key] = lb
            tk.Label(line, textvariable=lb, bg='white', fg='#8794A5', font=(FONTE, 8), width=13, anchor='e').pack(side='left', padx=(6, 0))
        tk.Label(panel, text=f'Frete-referência: piso ANTT da viagem cheia ÷ capacidade (CCD {m.CCD_REF} R$/km; CC {m.CC_REF} R$)'.replace('.', ','),
                 bg='white', fg='#8794A5', font=(FONTE, 7), wraplength=320, justify='left').pack(anchor='w', padx=18)
        ttk.Button(panel, text='Usar frete-referência ANTT', command=self._frete_ref).pack(fill='x', padx=18, pady=(6, 0))
        self.sim_message = tk.StringVar(value='')
        self.sim_msg_label = tk.Label(panel, textvariable=self.sim_message, bg='white', fg='#2E7D5B', wraplength=310,
                                      justify='left', font=(FONTE, 8))
        self.sim_msg_label.pack(anchor='w', padx=18, pady=8)

        result = ttk.Frame(body)
        result.pack(side='left', fill='both', expand=True)
        cards = tk.Frame(result, bg=BG)
        cards.pack(fill='x')
        for c in range(4):
            cards.columnconfigure(c, weight=1)
        self.result_values, self.result_delta = {}, {}
        for i, key in enumerate(m.INDICADORES + m.INDICADORES_ECON):
            card = tk.Frame(cards, bg='white', highlightbackground='#E3EAF2', highlightthickness=1)
            card.grid(row=i // 4, column=i % 4, sticky='nsew', padx=5, pady=4)
            tk.Label(card, text=m.NOMES_IND[key].upper(), bg='white', fg='#69788C', font=(FONTE, 8, 'bold')).pack(anchor='w', padx=14, pady=(9, 2))
            val = tk.StringVar(value='—')
            self.result_values[key] = val
            tk.Label(card, textvariable=val, bg='white', fg=NAVY, font=(FONTE, 15, 'bold')).pack(anchor='w', padx=14)
            dl = tk.StringVar(value='')
            self.result_delta[key] = dl
            tk.Label(card, textvariable=dl, bg='white', fg='#69788C', font=(FONTE, 8)).pack(anchor='w', padx=14, pady=(0, 9))
        chartbox = tk.Frame(result, bg='white', highlightbackground='#E3EAF2', highlightthickness=1)
        chartbox.pack(fill='both', expand=True, padx=5, pady=7)
        tk.Label(chartbox, text='Variação de cada indicador em relação ao cenário-base', bg='white', fg=NAVY,
                 font=(FONTE, 10, 'bold')).pack(anchor='w', padx=10, pady=(9, 2))
        self.sim_chart_frame = tk.Frame(chartbox, bg='white')
        self.sim_chart_frame.pack(fill='both', expand=True)
        ttk.Label(result, text='Modelo: viagens = teto(carga/capacidade) • distância total = viagens × distância • combustível = '
                               'distância total/consumo • custo = combustível × preço • receita = carga × frete • resultado = receita − custo total',
                  wraplength=860, font=(FONTE, 8)).pack(anchor='w', padx=8, pady=3, before=chartbox)

    @staticmethod
    def _fmt_param(v):
        return f'{v:g}'.replace('.', ',')

    def _read_inputs(self):
        vals = {k: m.parse_valor(self.vars[k].get(), m.NOMES[k]) for k in m.PARAMETROS + ['frete']}
        vals['outros_km'] = m.parse_valor(self.vars['outros_km'].get(), m.NOMES['outros_km'], permite_zero=True)
        return vals

    def _frete_ref(self):
        try:
            d = m.parse_valor(self.vars['distancia'].get(), m.NOMES['distancia'])
            c = m.parse_valor(self.vars['capacidade'].get(), m.NOMES['capacidade'])
        except ValueError as exc:
            self.sim_message.set(str(exc))
            return
        self.vars['frete'].set(self._fmt_param(round(m.frete_referencia(d, c), 2)))
        self._refresh_simulation()

    def _refresh_simulation(self):
        try:
            self.atual = self._read_inputs()
            r = m.simulate(**self.atual)
        except ValueError as exc:
            self.sim_msg_label.configure(fg='#B54747')
            self.sim_message.set(str(exc))
            self.status.set('Verifique os parâmetros da simulação')
            return
        r0 = m.simulate(**self.base)
        var = m.variacao_percentual(r, r0)
        fmt = {'viagens': lambda v: number(v, 0), 'distancia_total': lambda v: number(v, 1) + ' km',
               'litros': lambda v: number(v, 2) + ' L', 'custo': brl, 'receita': brl, 'custo_total': brl,
               'lucro': brl, 'margem': lambda v: number(v, 1) + '%'}
        for k in m.INDICADORES + m.INDICADORES_ECON:
            self.result_values[k].set(fmt[k](r[k]))
            d = var[k]
            unid = ' p.p.' if k == 'margem' else '%'
            dtxt = 'sem variação' if abs(d) < 1e-9 else f'{d:+.1f}{unid}'.replace('.', ',', 1)
            self.result_delta[k].set(f'Base: {fmt[k](r0[k])}  ({dtxt})')
        if r['lucro'] < 0:
            self.result_delta['lucro'].set(self.result_delta['lucro'].get() + '  • PREJUÍZO')
        for k in m.PARAMETROS + m.PARAMETROS_ECON:
            self.base_labels[k].set('base: ' + self._fmt_param(self.base[k]))
        for child in self.sim_chart_frame.winfo_children():
            child.destroy()
        self._chart(self.sim_chart_frame, g.fig_comparacao(self.base, self.atual), toolbar=False)
        self.sim_msg_label.configure(fg='#2E7D5B')
        self.sim_message.set('Cálculo atualizado.')
        self.status.set('Simulação recalculada com sucesso')

    def _set_base(self):
        try:
            self.base = self._read_inputs()
        except ValueError as exc:
            self.sim_msg_label.configure(fg='#B54747')
            self.sim_message.set(str(exc))
            return
        self._refresh_simulation()
        self._refresh_impacto()
        self.sim_message.set('Novo cenário-base definido. A aba "Análise de impacto" foi atualizada.')

    def _reset_sim(self):
        self.base = m.cenario_base_padrao(self.data['preco_nacional'])
        for k in m.PARAMETROS + m.PARAMETROS_ECON:
            self.vars[k].set(self._fmt_param(self.base[k]))
        self._refresh_simulation()
        self._refresh_impacto()

    def _export_comparacao(self):
        r0, r1 = m.simulate(**self.base), m.simulate(**self.atual)
        var = m.variacao_percentual(r1, r0)
        linhas = [{'item': m.NOMES[k], 'tipo': 'entrada', 'base': self.base[k], 'atual': self.atual[k],
                   'variacao_%': (self.atual[k] / self.base[k] - 1) * 100 if self.base[k] else None}
                  for k in m.PARAMETROS + m.PARAMETROS_ECON]
        linhas += [{'item': m.NOMES_IND[k], 'tipo': 'saída', 'base': r0[k], 'atual': r1[k],
                    'variacao_%': var[k]} for k in m.INDICADORES + m.INDICADORES_ECON]
        self._export_csv(pd.DataFrame(linhas), 'comparacao_cenarios.csv')

    # ------------------------------------------------------------------ análise de impacto
    def _impacto_tab(self):
        tab = self.tabs['impacto']
        top = ttk.Frame(tab)
        top.pack(fill='x', pady=(0, 6))
        ttk.Label(top, text='Análise de impacto do cenário-base', style='SectionBg.TLabel').pack(side='left')
        ttk.Button(top, text='Exportar sensibilidade (CSV)',
                   command=lambda: self._export_csv(m.sensibilidade(self.base, (-10, -1, 1, 10)), 'sensibilidade.csv')).pack(side='right')
        ttk.Button(top, text='Exportar figura atual (PNG)', command=self._export_fig_atual).pack(side='right', padx=6)
        self.impacto_info = tk.StringVar()
        ttk.Label(tab, textvariable=self.impacto_info, wraplength=1200, font=(FONTE, 9)).pack(anchor='w', pady=(0, 6))
        self.imp_nb = ttk.Notebook(tab)
        self.imp_nb.pack(fill='both', expand=True)
        self.imp_frames, self.imp_figs = {}, {}
        for key, txt in [('degraus', 'Carga × custo'), ('sens', 'Sensibilidade do custo'),
                         ('prop', 'Propagação'), ('uf', 'Custo por UF'),
                         ('lucro', 'Carga × resultado'), ('sens_lucro', 'Sensibilidade do resultado')]:
            f = tk.Frame(self.imp_nb, bg='white')
            self.imp_nb.add(f, text=txt)
            self.imp_frames[key] = f
        self._refresh_impacto()

    def _refresh_impacto(self):
        b, d = self.base, self.data
        builders = {
            'degraus': lambda: g.fig_degraus_carga(b),
            'sens': lambda: g.fig_sensibilidade(b),
            'prop': lambda: g.fig_propagacao(b),
            'uf': lambda: g.fig_custo_uf(b, d['preco_uf'], b['preco']),
            'lucro': lambda: g.fig_lucro_carga(b),
            'sens_lucro': lambda: g.fig_sensibilidade(b, indicador='lucro'),
        }
        for key, build in builders.items():
            for child in self.imp_frames[key].winfo_children():
                child.destroy()
            fig = build()
            self.imp_figs[key] = fig
            self._chart(self.imp_frames[key], fig)
        self.impacto_info.set('Cenário-base: ' + '  •  '.join(f'{m.NOMES[k]} = {self._fmt_param(b[k])}' for k in m.PARAMETROS + m.PARAMETROS_ECON))

    def _export_fig_atual(self):
        key = list(self.imp_frames)[self.imp_nb.index(self.imp_nb.select())]
        self._export_png(self.imp_figs[key], f'figura_{key}.png')

    # ------------------------------------------------------------------ gráficos das bases
    def _barh(self, labels, values, xlabel, fmt, figsize=(6.2, 3.5), money=False):
        fig = Figure(figsize=figsize, dpi=100)
        ax = fig.add_subplot(111)
        bars = ax.barh(labels, values, height=.62, color=g.AZUL)
        ax.set_xlabel(xlabel)
        g._estilo(ax, 'x')
        mx = max(values)
        for b, v in zip(bars, values):
            ax.text(v + mx * .012, b.get_y() + b.get_height() / 2, fmt(v), va='center', fontsize=8, color=g.TEXTO)
        ax.set_xlim(0, mx * 1.2)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f'{x:,.0f}'.replace(',', '.') if not money else f'{x:.1f}'.replace('.', ',')))
        fig.tight_layout()
        return fig

    def _fig_preco_top(self):
        dd = self.data['preco_uf'].head(10).sort_values('Média')
        return self._barh(dd['UF'], dd['Média'], 'R$/litro', lambda v: f'{v:.2f}'.replace('.', ','), money=True)

    def _fig_preco_uf(self):
        dd = self.data['preco_uf'].sort_values('Média')
        return self._barh(dd['UF'], dd['Média'], 'Preço médio (R$/litro)', lambda v: f'{v:.2f}'.replace('.', ','), (10, 5.2), money=True)

    def _fig_preco_tempo(self):
        dd = self.data['preco_data_conf']
        fig = Figure(figsize=(10, 3.4), dpi=100)
        ax = fig.add_subplot(111)
        ax.plot(dd['Data'], dd['Média'], marker='o', linewidth=2, markersize=5, color=g.AZUL)
        ax.set_ylabel('R$/litro')
        g._estilo(ax, 'y')
        fig.autofmt_xdate()
        for i in sorted({0, len(dd) - 1, int(dd['Média'].idxmin()), int(dd['Média'].idxmax())}):
            row = dd.iloc[i]
            ax.annotate(f"{row['Média']:.2f}".replace('.', ','), (row['Data'], row['Média']), xytext=(0, 8),
                        textcoords='offset points', ha='center', fontsize=8, color=g.TEXTO)
        fig.tight_layout()
        return fig

    def _fig_categoria(self):
        dd = self.data['categorias'].head(9).sort_values('Quantidade')
        labels = [c.title().replace('A ', 'a ').replace('T)', 't)') for c in dd['Categoria']]
        return self._barh(labels, dd['Quantidade'], 'Quantidade registrada', lambda v: number(v, 0), (6.6, 3.5))

    def _fig_uf(self):
        dd = self.data['frota_uf'].head(10).sort_values('Quantidade')
        return self._barh(dd['UF'], dd['Quantidade'], 'Veículos de tração', lambda v: number(v, 0), (10, 3.5))


if __name__ == '__main__':
    try:
        app = App()
        app.mainloop()
    except Exception as exc:
        print(f'Não foi possível iniciar o simulador: {exc}')
        raise
