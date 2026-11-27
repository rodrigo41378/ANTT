# -*- coding: utf-8 -*-
"""Modelo do Simulador de Operações Logísticas (sem interface gráfica).

Contém a leitura e o tratamento das bases ANP e RNTRC/ANTT, o modelo
matemático e as análises de cenários. É importado pela interface Tkinter
(simulador_logistico_tkinter.py), pelo gerador de gráficos
(gerar_graficos_artigo.py) e pelos testes (testes_modelo.py).

Regras do modelo:
    viagens        = teto(carga / capacidade)
    distância total = viagens × distância por viagem
    combustível (L) = distância total / consumo (km/L)
    custo (R$)      = combustível × preço do diesel (R$/L)

Extensão econômica (opcional, quando o frete é informado):
    receita          = carga × frete por tonelada (R$/t)
    custo total      = custo com combustível + outros custos (R$/km) × distância total
    resultado        = receita − custo total
    margem (%)       = resultado / receita × 100

Frete de referência: piso mínimo da ANTT para uma viagem com o veículo cheio,
dividido pela capacidade:  frete_ref = (distância × CCD + CC) / capacidade.
"""
from pathlib import Path
import math
import re

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
ANP_FILE = BASE_DIR / '10-diesel-gnv.csv'
RNTRC_FILE = BASE_DIR / 'rntrc-veiculos.csv'

PARAMETROS = ['carga', 'distancia', 'capacidade', 'consumo', 'preco']
NOMES = {
    'carga': 'Carga total (t)',
    'distancia': 'Distância por viagem (km)',
    'capacidade': 'Capacidade por caminhão (t)',
    'consumo': 'Consumo médio (km/L)',
    'preco': 'Preço do diesel (R$/L)',
}
PARAMETROS_ECON = ['frete', 'outros_km']
NOMES.update({'frete': 'Frete (R$/t)', 'outros_km': 'Outros custos (R$/km)'})
INDICADORES = ['viagens', 'distancia_total', 'litros', 'custo']
INDICADORES_ECON = ['receita', 'custo_total', 'lucro', 'margem']

# Coeficientes do piso mínimo de frete da ANTT (Tabela A – carga lotação, carga geral,
# 3 eixos), Portaria SUROC nº 22/2026 (reajusta o Anexo II da Resolução ANTT nº 5.867/2020),
# em vigor desde 30/09/2026.
CCD_REF = 5.2177   # R$/km
CC_REF = 541.86    # R$ por viagem
# 5 eixos (caminhão-trator + semirreboque), mesma tabela
CCD_REF_5E = 6.8284
CC_REF_5E = 657.56
# Consumo de referência da metodologia da ANTT (relatório técnico FEALQ/ESALQ-LOG, 2019)
CONSUMO_3E = 3.5   # km/L
CONSUMO_5E = 2.4   # km/L
NOMES_IND = {
    'viagens': 'Número de viagens',
    'distancia_total': 'Distância total (km)',
    'litros': 'Combustível (L)',
    'custo': 'Custo com combustível (R$)',
    'receita': 'Receita (R$)',
    'custo_total': 'Custo total (R$)',
    'lucro': 'Resultado operacional (R$)',
    'margem': 'Margem (%)',
}

# Tolerância para eliminar erros de ponto flutuante antes do arredondamento
# para cima (ex.: 2,1 / 0,7 = 3,0000000000000004 em binário).
_CASAS_TOLERANCIA = 9


# --------------------------------------------------------------------------
# Formatação e leitura de números no padrão brasileiro
# --------------------------------------------------------------------------
def brl(value):
    return ('R$ ' + f'{value:,.2f}').replace(',', 'X').replace('.', ',').replace('X', '.')


def number(value, decimals=1):
    return f'{value:,.{decimals}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


_MILHAR_SEM_DECIMAL = re.compile(r'^\d{1,3}(\.\d{3})+$')


def parse_valor(texto, nome='Valor', permite_zero=False):
    """Converte texto digitado no padrão brasileiro em número positivo.

    Aceita: '100', '2,5', '1.000' (mil), '1.000,5', '2.5' (decimal com ponto).
    Um texto como '1.000' ou '12.500' é interpretado como separador de milhar.
    """
    raw = str(texto).strip().replace(' ', '')
    if not raw:
        raise ValueError(f'{nome}: preencha o campo.')
    if ',' in raw:
        raw = raw.replace('.', '').replace(',', '.')
    elif _MILHAR_SEM_DECIMAL.match(raw):
        raw = raw.replace('.', '')
    try:
        val = float(raw)
    except ValueError:
        raise ValueError(f'{nome}: "{texto}" não é um número válido.') from None
    if not np.isfinite(val) or val < 0 or (val == 0 and not permite_zero):
        raise ValueError(f'{nome}: use um número maior que zero.' if not permite_zero
                         else f'{nome}: use um número igual ou maior que zero.')
    return val


def parse_br_series(series):
    return pd.to_numeric(series.astype(str).str.strip()
                         .str.replace('.', '', regex=False)
                         .str.replace(',', '.', regex=False), errors='coerce')


# --------------------------------------------------------------------------
# Modelo matemático
# --------------------------------------------------------------------------
def frete_referencia(distancia, capacidade, ccd=CCD_REF, cc=CC_REF):
    """Frete por tonelada equivalente ao piso mínimo da ANTT com o veículo cheio."""
    return (distancia * ccd + cc) / capacidade


def simulate(carga, distancia, capacidade, consumo, preco, frete=None, outros_km=0.0):
    vals = [carga, distancia, capacidade, consumo, preco]
    for nome, v in zip(PARAMETROS, vals):
        if v is None or not np.isfinite(v) or v <= 0:
            raise ValueError(f'{NOMES[nome]}: use um número maior que zero.')
    viagens = math.ceil(round(carga / capacidade, _CASAS_TOLERANCIA))
    distancia_total = viagens * distancia
    litros = distancia_total / consumo
    r = {
        'viagens': viagens, 'distancia_total': distancia_total,
        'litros': litros, 'custo': litros * preco,
    }
    if frete is not None:
        if not np.isfinite(frete) or frete <= 0:
            raise ValueError(f"{NOMES['frete']}: use um número maior que zero.")
        if outros_km is None or not np.isfinite(outros_km) or outros_km < 0:
            raise ValueError(f"{NOMES['outros_km']}: use um número igual ou maior que zero.")
        receita = carga * frete
        custo_total = r['custo'] + outros_km * distancia_total
        lucro = receita - custo_total
        r.update({
            'receita': receita, 'custo_total': custo_total, 'lucro': lucro,
            'margem': lucro / receita * 100,
            'lucro_por_t': lucro / carga,
            'frete_equilibrio': custo_total / carga,
            # preço do diesel que zera o resultado (mantidos os demais parâmetros)
            'preco_equilibrio': (receita - outros_km * distancia_total) / litros,
            'ocupacao': carga / (viagens * capacidade) * 100,
        })
    return r


def variacao_percentual(novo, base):
    """Variação percentual de cada indicador do cenário novo em relação à base.

    Para o resultado operacional, a variação é relativa ao módulo do valor-base.
    A margem é comparada em pontos percentuais (diferença simples).
    """
    out = {}
    for k in INDICADORES + INDICADORES_ECON:
        if k not in novo or k not in base:
            continue
        if k == 'margem':
            out[k] = novo[k] - base[k]
        elif base[k] == 0:
            out[k] = float('nan')
        else:
            out[k] = (novo[k] - base[k]) / abs(base[k]) * 100
    return out


def sensibilidade(base, variacoes=(-10, 10)):
    """Altera um parâmetro por vez (OFAT) e mede o efeito nos indicadores.

    Retorna um DataFrame com uma linha por (parâmetro, variação).
    """
    r0 = simulate(**base)
    params = PARAMETROS + (['frete'] if base.get('frete') else []) + \
        (['outros_km'] if base.get('outros_km') else [])
    linhas = []
    for p in params:
        for v in variacoes:
            cen = dict(base)
            cen[p] = base[p] * (1 + v / 100)
            r = simulate(**cen)
            var = variacao_percentual(r, r0)
            linhas.append({'parametro': p, 'nome': NOMES[p], 'variacao_entrada_%': v,
                           'valor_entrada': cen[p], **r,
                           **{f'var_{k}_%': var[k] for k in var}})
    return pd.DataFrame(linhas)


def curva(base, parametro, inicio, fim, passos=400):
    """Custo e viagens ao variar continuamente um parâmetro."""
    xs = np.linspace(inicio, fim, passos)
    linhas = []
    for x in xs:
        cen = dict(base)
        cen[parametro] = float(x)
        r = simulate(**cen)
        linhas.append({parametro: float(x), **r})
    return pd.DataFrame(linhas)


def custo_por_uf(base, preco_uf):
    """Custo do cenário-base usando o preço médio do diesel de cada UF."""
    linhas = []
    for _, row in preco_uf.iterrows():
        cen = dict(base)
        cen['preco'] = float(row['Média'])
        r = simulate(**cen)
        linhas.append({'UF': row['UF'], 'preco': cen['preco'], 'custo': r['custo'],
                       'lucro': r.get('lucro'), 'margem': r.get('margem')})
    return pd.DataFrame(linhas).sort_values('custo').reset_index(drop=True)


# --------------------------------------------------------------------------
# Bases de dados
# --------------------------------------------------------------------------
def load_data(min_registros_dia=30):
    missing = [p.name for p in (ANP_FILE, RNTRC_FILE) if not p.exists()]
    if missing:
        raise FileNotFoundError('Não encontrei os arquivos: ' + ', '.join(missing) +
                                '\n\nColoque os dois CSVs na mesma pasta deste programa.')

    anp = pd.read_csv(ANP_FILE, sep=';', encoding='utf-8-sig', dtype=str)
    rntrc = pd.read_csv(RNTRC_FILE, sep=';', encoding='latin1', dtype=str)
    required_anp = {'Produto', 'Data da Coleta', 'Estado - Sigla', 'Valor de Venda', 'Unidade de Medida'}
    required_rntrc = {'Tipo de Veículo', 'UF do Veículo', 'Categoria', 'Ano de Fabricação do Veículo', 'Quantidade'}
    if not required_anp.issubset(anp.columns):
        raise ValueError('A base ANP não contém todas as colunas esperadas.')
    if not required_rntrc.issubset(rntrc.columns):
        raise ValueError('A base RNTRC não contém todas as colunas esperadas.')

    # ANP: somente Diesel S10 em R$/litro
    anp['Produto'] = anp['Produto'].astype(str).str.strip().str.upper()
    anp['Preço'] = parse_br_series(anp['Valor de Venda'])
    anp['Data'] = pd.to_datetime(anp['Data da Coleta'], format='%d/%m/%Y', errors='coerce')
    diesel = anp[(anp['Produto'] == 'DIESEL S10') &
                 anp['Unidade de Medida'].str.contains('litro', case=False, na=False)].copy()
    diesel = diesel.dropna(subset=['Preço', 'Data', 'Estado - Sigla'])
    if diesel.empty:
        raise ValueError('Não há registros válidos de Diesel S10 em R$/litro na base ANP.')

    # RNTRC: quantidades agregadas; tração e implementos separados
    rntrc['Quantidade_num'] = pd.to_numeric(rntrc['Quantidade'], errors='coerce')
    rntrc['Ano_num'] = pd.to_numeric(rntrc['Ano de Fabricação do Veículo'], errors='coerce')
    for col in ['Tipo de Veículo', 'Categoria', 'UF do Veículo']:
        rntrc[col] = rntrc[col].astype(str).str.strip()
    rntrc['UF do Veículo'] = rntrc['UF do Veículo'].str.upper()
    rntrc = rntrc.dropna(subset=['Quantidade_num', 'UF do Veículo', 'Categoria'])
    tipo = rntrc['Tipo de Veículo'].str.casefold()
    tracao = rntrc[tipo == 'tração'].copy()
    implementos = rntrc[tipo == 'implemento'].copy()
    if tracao.empty:
        raise ValueError('Não foram encontrados veículos do tipo Tração na base RNTRC.')

    preco_uf = diesel.groupby('Estado - Sigla')['Preço'].agg(['mean', 'median', 'count']).reset_index()
    preco_uf.columns = ['UF', 'Média', 'Mediana', 'Registros']
    preco_uf = preco_uf.sort_values('Média', ascending=False).reset_index(drop=True)

    preco_data = diesel.groupby('Data')['Preço'].agg(['mean', 'count']).reset_index().sort_values('Data')
    preco_data.columns = ['Data', 'Média', 'Registros']
    # Dias com poucas coletas (fins de semana) geram médias instáveis
    preco_data_conf = preco_data[preco_data['Registros'] >= min_registros_dia].reset_index(drop=True)

    frota_uf = tracao.groupby('UF do Veículo')['Quantidade_num'].sum().sort_values(ascending=False).reset_index()
    frota_uf.columns = ['UF', 'Quantidade']
    categorias = tracao.groupby('Categoria')['Quantidade_num'].sum().sort_values(ascending=False).reset_index()
    categorias.columns = ['Categoria', 'Quantidade']

    return {
        'anp': diesel, 'rntrc': rntrc, 'tracao': tracao,
        'preco_uf': preco_uf, 'preco_data': preco_data, 'preco_data_conf': preco_data_conf,
        'min_registros_dia': min_registros_dia,
        'frota_uf': frota_uf, 'categorias': categorias,
        'preco_nacional': round(float(diesel['Preço'].mean()), 2),
        'preco_mediana': float(diesel['Preço'].median()),
        'registros_anp': len(diesel), 'periodo_ini': diesel['Data'].min(),
        'periodo_fim': diesel['Data'].max(),
        'qtd_rntrc': float(rntrc['Quantidade_num'].sum()),
        'qtd_tracao': float(tracao['Quantidade_num'].sum()),
        'qtd_implementos': float(implementos['Quantidade_num'].sum()),
        'ufs_anp': int(diesel['Estado - Sigla'].nunique()),
        'ufs_rntrc': int(rntrc['UF do Veículo'].nunique()),
    }


def cenario_base_padrao(preco, economico=True):
    base = {'carga': 100.0, 'distancia': 500.0, 'capacidade': 10.0, 'consumo': CONSUMO_3E, 'preco': float(preco)}
    if economico:
        base['frete'] = round(frete_referencia(base['distancia'], base['capacidade']), 2)
        base['outros_km'] = 0.0
    return base
