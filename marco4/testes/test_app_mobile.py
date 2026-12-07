"""Marco 4: testes das rotas do app Android do cuidador (token e reconhecimento).

Rodar: python -m unittest -v test_app_mobile   (dentro de marco4/testes)
"""
import hashlib
import json
import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from itsdangerous import URLSafeTimedSerializer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'api'))
from app import create_app  # noqa: E402
from test_api import CHAVE, assinar  # noqa: E402

SEGREDO = 'teste-servidor-possui-chave-grande-para-assinatura-123'
ESTADO = '/api/pacientes/patient-0042/estado'
COMANDO = '/api/pacientes/patient-0042/comando'


class TestarAppMobile(unittest.TestCase):
    def setUp(self):
        self.senha = 'Senha-de-aula-9!'
        sal = secrets.token_bytes(16)
        derivada = hashlib.scrypt(self.senha.encode(), salt=sal, n=2**14, r=8, p=1)
        env = {
            'APP_SECRET_KEY': SEGREDO,
            'DEVICE_API_KEY': CHAVE,
            'CUIDADOR_USUARIO': 'cuidador01',
            'CUIDADOR_SENHA_HASH': f'scrypt${sal.hex()}${derivada.hex()}',
            'DEVICE_ID': 'esp32-borda-01',
            'PATIENT_ID': 'patient-0042',
            'DATABASE_URL': '',
        }
        with patch.dict(os.environ, env):
            self.client = TestClient(create_app())
        self.relogio = 1000.0
        patcher = patch('app.time.monotonic', lambda: self.relogio)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.seq_ms = 0

    def tearDown(self):
        self.client.close()

    # ---------- ajudantes ----------
    def login_app(self, senha=None):
        return self.client.post('/api/app/login',
                                json={'usuario': 'cuidador01', 'senha': senha or self.senha})

    def cabecalho(self, token):
        return {'Authorization': f'Bearer {token}'}

    def token(self):
        r = self.login_app()
        self.assertEqual(r.status_code, 200)
        return r.json()['token']

    def lote_esp32(self, fc, g=1.0):
        self.relogio += 3
        corpo = json.dumps({'deviceId': 'esp32-borda-01', 'entityId': 'patient-0042',
                            'loteId': f'AB12CD34-{int(self.relogio)}',
                            'leituras': [{'fc': fc, 'g': g}] * 3}).encode()
        r = self.client.post('/api/leituras', content=corpo, headers={
            'Content-Type': 'application/json', **assinar('POST', '/api/leituras', corpo)})
        self.assertEqual(r.status_code, 200)
        return r.json()

    # ---------- autenticação: token ----------
    def test_login_app_devolve_token_e_senha_errada_401(self):
        self.assertEqual(self.login_app('errada').status_code, 401)
        self.assertEqual(self.client.post('/api/app/login', content=b'nao-json').status_code, 400)
        d = self.login_app().json()
        self.assertEqual(d['tipo'], 'Bearer')
        self.assertEqual(d['paciente'], 'patient-0042')
        r = self.client.get(ESTADO, headers=self.cabecalho(d['token']))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['estado'], 'SEM_DADOS')
        self.assertNotIn('set-cookie', r.headers)      # o app não depende de cookie

    def test_token_invalido_401(self):
        forjado = URLSafeTimedSerializer('outro-segredo-qualquer-com-32-caracteres!',
                                         salt='coisos-app-token-v1').dumps(
            {'u': 'cuidador01', 'p': 'patient-0042'})
        for cabecalho in ({'Authorization': 'Bearer lixo'},
                          {'Authorization': 'Bearer '},
                          {'Authorization': f'Basic {self.token()}'},
                          self.cabecalho(forjado)):
            with self.subTest(cabecalho=cabecalho['Authorization'][:12]):
                self.assertEqual(self.client.get(ESTADO, headers=cabecalho).status_code, 401)
                self.assertEqual(self.client.post(COMANDO, headers=cabecalho).status_code, 401)

    def test_token_expirado_401(self):
        token = self.token()
        with patch('app.TOKEN_APP_VALIDADE_S', -1):
            self.assertEqual(self.client.get(ESTADO, headers=self.cabecalho(token)).status_code, 401)

    def test_token_de_outro_paciente_403(self):
        cab = self.cabecalho(self.token())
        self.assertEqual(self.client.get('/api/pacientes/patient-9999/estado', headers=cab).status_code, 403)
        self.assertEqual(self.client.get('/api/pacientes/patient-9999/historico', headers=cab).status_code, 403)
        self.assertEqual(self.client.post('/api/pacientes/patient-9999/comando', headers=cab).status_code, 403)

    # ---------- o app é só do cuidador ----------
    def test_app_nao_envia_leituras(self):
        """O app não é produtor de telemetria: a rota de leituras do celular não existe."""
        r = self.client.post('/api/app/leituras', headers=self.cabecalho(self.token()),
                             json={'entityId': 'patient-0042', 'intensidade': 0.5, 'capturadoEmMs': 1})
        self.assertIn(r.status_code, (404, 405))
        self.assertNotIn('celular', self.client.get(ESTADO, headers=self.cabecalho(self.token())).json())

    def test_contexto_vem_do_mpu6050_do_esp32(self):
        token = self.token()
        for _ in range(5):                 # FC alta com o MPU6050 em movimento
            self.assertNotEqual(self.lote_esp32(120, g=1.6)['estado'], 'ATENCAO')
        d = self.client.get(ESTADO, headers=self.cabecalho(token)).json()
        self.assertEqual((d['estado'], d['resumo']['movimento']), ('NORMAL', 'ACTIVE'))
        self.assertEqual(self.client.post(COMANDO, headers=self.cabecalho(token)).status_code, 409)

    # ---------- ciclo 2 pelo app ----------
    def test_app_reconhece_alerta_com_token(self):
        token = self.token()
        for _ in range(5):
            self.lote_esp32(120)
        criado = self.client.post(COMANDO, headers=self.cabecalho(token))
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(criado.json()['canal'], 'app')
        self.assertEqual(self.client.get(ESTADO, headers=self.cabecalho(token)).json()['comando']['status'],
                         'PENDENTE')


if __name__ == '__main__':
    unittest.main()
