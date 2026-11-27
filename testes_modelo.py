# -*- coding: utf-8 -*-
"""Testes de verificação do modelo (seção 3.6 do artigo).

Execução:  python -m unittest testes_modelo -v
"""
import math
import unittest

import modelo_logistico as m


class TestModelo(unittest.TestCase):
    def test_cenario_base_calculo_manual(self):
        r = m.simulate(100, 500, 10, 2.5, 6.00)
        self.assertEqual(r['viagens'], 10)
        self.assertEqual(r['distancia_total'], 5000)
        self.assertAlmostEqual(r['litros'], 2000)
        self.assertAlmostEqual(r['custo'], 12000)

    def test_cenarios_do_artigo(self):
        self.assertAlmostEqual(m.simulate(100, 500, 10, 2.5, 7.00)['custo'], 14000)
        r = m.simulate(120, 500, 10, 2.5, 6.00)
        self.assertEqual((r['viagens'], r['distancia_total']), (12, 6000))
        self.assertAlmostEqual(r['litros'], 2400)
        self.assertAlmostEqual(r['custo'], 14400)

    def test_carga_nao_multipla_arredonda_para_cima(self):
        self.assertEqual(m.simulate(101, 500, 10, 2.5, 6)['viagens'], 11)
        self.assertEqual(m.simulate(0.5, 500, 10, 2.5, 6)['viagens'], 1)

    def test_erro_de_ponto_flutuante_corrigido(self):
        # Na versão original, 2,1 / 0,7 = 3,0000000000000004 gerava 4 viagens.
        self.assertEqual(m.simulate(2.1, 1, 0.7, 1, 1)['viagens'], 3)
        erros = []
        for n in range(1, 200):
            for c in range(1, 100):
                cap = c / 10
                carga = round(n * cap, 2)
                if m.simulate(carga, 1, cap, 1, 1)['viagens'] != n:
                    erros.append((carga, cap))
        self.assertEqual(erros, [])

    def test_entradas_invalidas(self):
        for args in [(0, 1, 1, 1, 1), (1, 1, -1, 1, 1), (1, 1, 1, 0, 1),
                     (float('nan'), 1, 1, 1, 1), (float('inf'), 1, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                m.simulate(*args)

    def test_leitura_padrao_brasileiro(self):
        casos = {'100': 100, '2,5': 2.5, '1.000': 1000, '12.500': 12500,
                 '1.000,5': 1000.5, '2.5': 2.5, ' 7,35 ': 7.35}
        for txt, esperado in casos.items():
            self.assertAlmostEqual(m.parse_valor(txt), esperado, msg=txt)
        for txt in ['', 'abc', '-5', '0', '1,2,3']:
            with self.assertRaises(ValueError, msg=txt):
                m.parse_valor(txt)

    def test_mensagens_em_portugues(self):
        with self.assertRaisesRegex(ValueError, 'não é um número válido'):
            m.parse_valor('abc', 'Carga')

    def test_sensibilidade_proporcionais(self):
        base = m.cenario_base_padrao(7.35)
        df = m.sensibilidade(base, (10,)).set_index('parametro')
        self.assertAlmostEqual(df.loc['preco', 'var_custo_%'], 10)
        self.assertAlmostEqual(df.loc['distancia', 'var_custo_%'], 10)
        self.assertAlmostEqual(df.loc['consumo', 'var_custo_%'], (1 / 1.1 - 1) * 100)
        # preço não afeta viagens, distância nem litros
        for k in ['viagens', 'distancia_total', 'litros']:
            self.assertAlmostEqual(df.loc['preco', f'var_{k}_%'], 0)

    def test_sensibilidade_assimetrica_capacidade(self):
        base = m.cenario_base_padrao(7.35)
        df = m.sensibilidade(base, (-10, 10)).set_index(['parametro', 'variacao_entrada_%'])
        self.assertAlmostEqual(df.loc[('capacidade', -10), 'var_custo_%'], 20)
        self.assertAlmostEqual(df.loc[('capacidade', 10), 'var_custo_%'], 0)

    def test_monotonia(self):
        base = m.cenario_base_padrao(7.35)
        df = m.curva(base, 'carga', 50, 150, 300)
        self.assertTrue((df['custo'].diff().dropna() >= -1e-9).all())


class TestEconomico(unittest.TestCase):
    def setUp(self):
        self.base = m.cenario_base_padrao(7.35)

    def test_frete_referencia_antt(self):
        # (500 km × 5,2177 + 541,86) / 10 t = 315,07 R$/t (Portaria SUROC nº 22/2026, 3 eixos)
        self.assertAlmostEqual(m.frete_referencia(500, 10), 315.071)

    def test_resultado_calculo_manual(self):
        r = m.simulate(100, 500, 10, 2.5, 7.35, frete=259.08, outros_km=0)
        self.assertAlmostEqual(r['receita'], 25908)
        self.assertAlmostEqual(r['lucro'], 25908 - 14700)
        self.assertAlmostEqual(r['margem'], (25908 - 14700) / 25908 * 100)
        r2 = m.simulate(100, 500, 10, 2.5, 7.35, frete=259.08, outros_km=2)
        self.assertAlmostEqual(r2['custo_total'], 14700 + 2 * 5000)

    def test_equilibrio(self):
        r = m.simulate(**self.base)
        # com o frete de equilíbrio, o resultado é zero
        r_eq = m.simulate(**{**self.base, 'frete': r['frete_equilibrio']})
        self.assertAlmostEqual(r_eq['lucro'], 0, places=6)
        r_p = m.simulate(**{**self.base, 'preco': r['preco_equilibrio']})
        self.assertAlmostEqual(r_p['lucro'], 0, places=6)

    def test_hipotese_mais_carga_menos_lucro(self):
        # H2 refutada: +1% de carga reduz o resultado (cálculo manual: 31.822,07 - 11.550 = 20.272,07)
        r0 = m.simulate(**self.base)
        r1 = m.simulate(**{**self.base, 'carga': 101})
        self.assertLess(r1['lucro'], r0['lucro'])
        self.assertAlmostEqual(r0['lucro'], 31507 - 10500)
        self.assertAlmostEqual(r1['lucro'], 101 * 315.07 - 11550)

    def test_viagem_pouco_ocupada_reduz_resultado(self):
        r10 = m.simulate(**{**self.base, 'carga': 10})
        r11 = m.simulate(**{**self.base, 'carga': 11})
        self.assertLess(r11['lucro'], r10['lucro'])
        # com frete abaixo do equilíbrio da 2ª viagem, a operação dá prejuízo
        r11b = m.simulate(**{**self.base, 'carga': 11, 'frete': 150})
        self.assertLess(r11b['lucro'], 0)

    def test_outros_custos_invalidos(self):
        with self.assertRaises(ValueError):
            m.simulate(**{**self.base, 'outros_km': -1})
        with self.assertRaises(ValueError):
            m.simulate(**{**self.base, 'frete': 0})
        self.assertEqual(m.parse_valor('0', 'x', permite_zero=True), 0)


class TestBases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = m.load_data()

    def test_anp(self):
        self.assertEqual(self.d['ufs_anp'], 27)
        self.assertGreater(self.d['registros_anp'], 0)
        self.assertTrue((self.d['anp']['Preço'] > 0).all())

    def test_rntrc_soma_quantidades(self):
        d = self.d
        self.assertAlmostEqual(d['qtd_tracao'] + d['qtd_implementos'], d['qtd_rntrc'])
        self.assertAlmostEqual(d['frota_uf']['Quantidade'].sum(), d['qtd_tracao'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
