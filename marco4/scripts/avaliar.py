"""Avaliação reprodutível do Marco 4 (números usados no artigo).

Na raiz:  .\\.venv\\Scripts\\python.exe marco4\\scripts\\avaliar.py
Não precisa de Wokwi, banco nem rede: a API roda no próprio processo
(TestClient) e a regra é exercitada com relógio simulado.

Mede:
  1. latência de processamento na API (HMAC/token + fila FIFO + regra);
  2. custo do login do app (scrypt);
  3. ciclo de reconhecimento: comando do cuidador + entrega ao ESP32 + ACK;
  4. tempos de decisão da regra em segundos simulados;
  5. efeito do contexto de atividade (MPU6050 do ESP32) nos alertas.
"""
import hashlib
import hmac
import json
import os
import secrets
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

API = Path(__file__).resolve().parents[1] / 'api'
sys.path.insert(0, str(API))

from fastapi.testclient import TestClient  # noqa: E402

import app as modulo_app  # noqa: E402
from regra import Monitor  # noqa: E402

CHAVE = 'chave-de-avaliacao-com-mais-de-24-caracteres'
SENHA = 'senha-de-avaliacao'
N = 300


def criar_cliente():
    sal = secrets.token_bytes(16)
    derivada = hashlib.scrypt(SENHA.encode(), salt=sal, n=2**14, r=8, p=1)
    env = {'APP_SECRET_KEY': 'segredo-de-avaliacao-com-mais-de-32-caracteres!!',
           'DEVICE_API_KEY': CHAVE, 'CUIDADOR_USUARIO': 'cuidador01',
           'CUIDADOR_SENHA_HASH': f'scrypt${sal.hex()}${derivada.hex()}',
           'DEVICE_ID': 'esp32-borda-01', 'PATIENT_ID': 'patient-0042', 'DATABASE_URL': ''}
    with patch.dict(os.environ, env):
        return TestClient(modulo_app.create_app())


def assinar(rota, corpo, metodo='POST'):
    ts = str(int(time.time()))
    msg = f'{ts}\n{metodo} {rota}\n'.encode() + corpo
    return {'X-Timestamp': ts, 'X-Assinatura': hmac.new(CHAVE.encode(), msg, hashlib.sha256).hexdigest(),
            'Content-Type': 'application/json'}


def resumo_ms(amostras):
    ordenadas = sorted(amostras)
    p95 = ordenadas[int(0.95 * (len(ordenadas) - 1))]
    return (f'media {statistics.mean(amostras):.2f} ms | mediana {statistics.median(amostras):.2f} ms'
            f' | p95 {p95:.2f} ms | n={len(amostras)}')


def medir_latencias():
    cliente = criar_cliente()
    lotes = []
    for i in range(N):
        corpo = json.dumps({'deviceId': 'esp32-borda-01', 'entityId': 'patient-0042',
                            'loteId': f'aval-{i}', 'leituras': [{'fc': 80, 'g': 1.0}] * 3}).encode()
        inicio = time.perf_counter()
        r = cliente.post('/api/leituras', content=corpo, headers=assinar('/api/leituras', corpo))
        lotes.append((time.perf_counter() - inicio) * 1000)
        assert r.status_code == 200, r.text

    logins = []
    for _ in range(20):
        inicio = time.perf_counter()
        r = cliente.post('/api/app/login', json={'usuario': 'cuidador01', 'senha': SENHA})
        logins.append((time.perf_counter() - inicio) * 1000)
        assert r.status_code == 200
    token = r.json()['token']

    estados = []
    for _ in range(N):
        inicio = time.perf_counter()
        cliente.get('/api/pacientes/patient-0042/estado', headers={'Authorization': f'Bearer {token}'})
        estados.append((time.perf_counter() - inicio) * 1000)
    cliente.close()
    return {'lote ESP32 (HMAC + fila + regra)': resumo_ms(lotes),
            'consulta de estado pelo app (token)': resumo_ms(estados),
            'login do app (scrypt n=2^14)': resumo_ms(logins)}


def medir_reconhecimento():
    """Ciclo 2 (segundo produtor): o cuidador reconhece pelo app, o ESP32 busca e confirma."""
    relogio = [1000.0]
    with patch('app.time.monotonic', lambda: relogio[0]):
        cliente = criar_cliente()
        for i in range(5):                            # FC 120 em repouso até ATENCAO
            relogio[0] += 3
            corpo = json.dumps({'deviceId': 'esp32-borda-01', 'entityId': 'patient-0042',
                                'loteId': f'rec-{i}', 'leituras': [{'fc': 120, 'g': 1.0}] * 3}).encode()
            cliente.post('/api/leituras', content=corpo, headers=assinar('/api/leituras', corpo))
        token = cliente.post('/api/app/login', json={'usuario': 'cuidador01', 'senha': SENHA}).json()['token']
        app_cab = {'Authorization': f'Bearer {token}'}
        rota_cmd = '/api/dispositivo/comando?deviceId=esp32-borda-01&entityId=patient-0042'
        comandos, ciclos = [], []
        for _ in range(N):
            inicio = time.perf_counter()
            r = cliente.post('/api/pacientes/patient-0042/comando', headers=app_cab)
            comandos.append((time.perf_counter() - inicio) * 1000)
            assert r.status_code == 201, r.text
            cmd = cliente.get(rota_cmd, headers=assinar(rota_cmd, b'', 'GET')).json()
            ack = json.dumps({'deviceId': 'esp32-borda-01', 'entityId': 'patient-0042',
                              'commandId': cmd['commandId']}).encode()
            r = cliente.post('/api/dispositivo/comando/ack', content=ack,
                             headers=assinar('/api/dispositivo/comando/ack', ack))
            ciclos.append((time.perf_counter() - inicio) * 1000)
            assert r.json()['status'] == 'EXECUTADO', r.text
        cliente.close()
    return {'reconhecer alerta pelo app (token + comando)': resumo_ms(comandos),
            'ciclo completo (comando + entrega ao ESP32 + ACK)': resumo_ms(ciclos)}


# ---------------- regra com relógio simulado ----------------
LOTE_S = 3


def simular(duracao_s, fc_em, g_em=lambda t: 1.0):
    """Lote de 3 leituras (FC e aceleração do MPU6050) a cada 3 s. Devolve as transições."""
    m, eventos = Monitor(), []
    for t in range(LOTE_S, duracao_s + 1, LOTE_S):
        ev = m.adicionar([{'fc': fc_em(t - k), 'g': g_em(t - k)} for k in (2, 1, 0)], t)
        if ev:
            eventos.append((t, ev['estado'], ev['razao']))
    return eventos


def primeira(eventos, estado, depois=0):
    return next((t for t, e, _ in eventos if e == estado and t >= depois), None)


def medir_regra():
    r = {}
    # FC normal por 30 s e depois 120 bpm em repouso.
    ev = simular(120, lambda t: 80 if t < 30 else 120)
    t_atencao = primeira(ev, 'ATENCAO', 30)
    r['tempo ate NORMAL a partir do inicio (janela cheia)'] = f'{primeira(ev, "NORMAL")} s'
    r['tempo ate ATENCAO depois que a FC sobe para 120 bpm'] = f'{t_atencao - 30} s'
    # Saída com histerese: 120 -> 95 (entre 92 e 100) -> 85.
    ev = simular(150, lambda t: 120 if t < 60 else (95 if t < 100 else 85))
    saida95 = [x for x in ev if 60 <= x[0] < 100 and x[1] == 'NORMAL']
    r['FC em 95 bpm (entre 92 e 100) encerra o alerta?'] = 'nao (histerese)' if not saida95 else 'sim'
    r['tempo ate NORMAL depois que a FC cai para 85 bpm'] = f'{primeira(ev, "NORMAL", 100) - 100} s'

    # Contexto de atividade (MPU6050) em 10 minutos de FC 120 bpm.
    rep = simular(600, lambda t: 120)
    mov = simular(600, lambda t: 120, g_em=lambda t: 1.6)
    r['alertas em 10 min de FC 120 em repouso'] = str(sum(1 for _, e, _ in rep if e == 'ATENCAO'))
    r['alertas em 10 min de FC 120 em movimento'] = str(sum(1 for _, e, _ in mov if e == 'ATENCAO'))
    # Paciente começa a se mexer com o alerta ativo (60 s) e para aos 120 s.
    ev = simular(200, lambda t: 120, g_em=lambda t: 1.6 if 60 <= t < 120 else 1.0)
    r['alerta ativo: tempo ate NORMAL depois que o paciente se mexe'] = f'{primeira(ev, "NORMAL", 60) - 60} s'
    r['paciente volta ao repouso: tempo ate o alerta voltar'] = f'{primeira(ev, "ATENCAO", 120) - 120} s'
    return r


if __name__ == '__main__':
    print(f'# Avaliacao Marco 4 | Python {sys.version.split()[0]} | {sys.platform}')
    for titulo, bloco in [('Latencia na API (em processo, sem rede)', medir_latencias()),
                          ('Ciclo de reconhecimento (segundo produtor: cuidador)', medir_reconhecimento()),
                          ('Regra com relogio simulado (lote a cada 3 s)', medir_regra())]:
        print(f'\n## {titulo}')
        for nome, valor in bloco.items():
            print(f'- {nome}: {valor}')
