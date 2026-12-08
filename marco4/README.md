# Marco 4 — Monitoramento ubíquo com app Android e mudança de contexto

**Universidade Federal de Goiás · INF · Software para Sistemas Ubíquos (INF0483) · 2026/2**
Equipe: Felipe Alves, Felipe O Carvalho, Matheus Augusto e Murilo Bernardo.

Um ESP32 virtual (Wokwi) mede a frequência cardíaca (FC) sintética e o movimento de um paciente fictício e envia lotes assinados para uma API FastAPI.
O acelerômetro MPU6050 do ESP32 informa se o paciente está em repouso ou em movimento, e esse contexto **suprime o alerta de FC alta** durante o movimento.
A API coloca os lotes numa fila FIFO e decide o estado (`NORMAL`, `ATENCAO`, `DADOS_INSUFICIENTES`).
No Marco 4, o **app Android é só do cuidador**: ele acompanha o estado e é o **segundo produtor**, ao reconhecer o alerta (comando `RECONHECER_ALERTA`). O app não envia leituras (D37).
Os estados, leituras e comandos ficam gravados no **TimescaleDB**.
O reconhecimento, feito pelo app ou pelo painel web, silencia o buzzer do ESP32, que confirma com ACK; o LED continua aceso e o estado não muda (D14).

> **Escopo:** protótipo acadêmico com dados sintéticos e identificadores fictícios, sem finalidade médica. Nenhum dado pessoal real é coletado.

---

## Vídeo do Marco 4

**Link:** _a preencher depois da gravação_ · roteiro em [`docs/roteiro-video-marco4.md`](docs/roteiro-video-marco4.md)
**Versão demonstrada:** tag `marco4`, commit _a preencher_.

---

## Itens obrigatórios do Marco 4

| Item | Onde está | Situação |
|---|---|---|
| **1. Aplicativo móvel** | Código em [`mobile/`](mobile/) (Kotlin + Compose) · instruções em [`mobile/README.md`](mobile/README.md) · APK em [`apk/`](apk/) · contrato em [`contrato/app-v1.json`](contrato/app-v1.json) | ✅ APK testado no emulador, no ensaio completo com Wokwi e TimescaleDB ([verificação, seção 2](docs/verificacao.md#2-ensaio-com-o-sistema-completo), prints em [`docs/evidencias/app/completo/`](docs/evidencias/app/completo/)); sem teste em celular físico (decisão do grupo) |
| **2. Persistência de dados** (banco temporal) | [`api/armazenamento.py`](api/armazenamento.py), esquema em [`api/sql/timescaledb.sql`](api/sql/timescaledb.sql) (3 hypertables) · verificação em [`scripts/verificar_banco.py`](scripts/verificar_banco.py) | ✅ TimescaleDB, verificado no ensaio: dados preservados depois de reiniciar a API ([2.2](docs/verificacao.md#22-persistência)) |
| **3. Testes automatizados** | [`testes/`](testes/), 47 testes da API (2 com TimescaleDB real, que rodam no CI) + 22 testes de unidade do app ([`mobile/app/src/test/`](mobile/app/src/test/)) + 2 testes instrumentados Compose (tela de login) · comandos, módulos e resultados em [`docs/verificacao.md`](docs/verificacao.md) · CI em [`../.github/workflows/testes.yml`](../.github/workflows/testes.yml) com relatório JUnit | ✅ unitários e de API |
| **4. Documentação técnica de implantação** | [`docs/implantacao.md`](docs/implantacao.md): versões, credenciais de teste, banco, ordem de execução e APK | ✅ |
| **5. Relatório técnico (artigo)** | [`docs/artigo.pdf`](docs/artigo.pdf), 15 páginas · fonte LaTeX em [`docs/artigo/artigo.tex`](docs/artigo/artigo.tex) · números de [`scripts/avaliar.py`](scripts/avaliar.py) | ✅ com o ensaio completo (Seções 6.5 e 6.6) |

### O app em funcionamento

Prints do ensaio completo (27/11/2026): ESP32 com sensor de pulso no Wokwi, API com TimescaleDB, túnel HTTPS e o APK no emulador (Android API 37). O ensaio foi feito com a versão anterior do app, que ainda enviava o movimento do celular; os prints abaixo são os recortes usados no artigo, sem o rodapé do acelerômetro, e mostram só o que continua valendo (D37). Roteiro, horários e consultas SQL na [verificação, seção 2](docs/verificacao.md#2-ensaio-com-o-sistema-completo).

| FC alta em repouso | Alerta reconhecido | Movimento no ESP32 | ESP32 sem rede |
|:-:|:-:|:-:|:-:|
| <img src="docs/artigo/fig/app-c03-atencao.png" width="180" alt="Atenção: FC de 130 bpm com o paciente em repouso e o botão Reconhecer alerta"> | <img src="docs/artigo/fig/app-c04-reconhecido.png" width="180" alt="Alerta reconhecido: alarme silenciado no dispositivo"> | <img src="docs/artigo/fig/app-c07-movimento-esp32.png" width="180" alt="Tudo bem: movimento medido pelo ESP32 explica a FC alta"> | <img src="docs/artigo/fig/app-c08-esp32-sem-rede.png" width="180" alt="Sem leituras suficientes: dispositivo sem contato"> |
| `ATENCAO`; o botão fica ativo | O ESP32 silencia o buzzer e devolve o ACK; o botão some | O MPU6050 indica movimento e o alerta é suprimido | O ESP32 entra em modo local; o app mostra a falta de dados |

### Requisitos mantidos

| Requisito | Onde está |
|---|---|
| Dois produtores, decisão e resposta | Produtor 1: ESP32, lotes de FC e movimento ([`produtor/sketch.ino`](produtor/sketch.ino)) · decisão: [`api/regra.py`](api/regra.py) · Produtor 2: o cuidador, pelo app ou pelo painel, com o comando `RECONHECER_ALERTA` → ESP32 silencia o buzzer → ACK |
| Mudança de contexto | O MPU6050 do ESP32 classifica cada leitura como repouso (até 0,15 g de diferença de 1 g) ou movimento; na janela de 5 leituras vale a maioria. Em movimento, o alerta de FC alta é suprimido ou encerrado. Decisões D27 (substituída) e D37 em [`docs/decisoes.md`](docs/decisoes.md) |
| Contratos e validação | ESP32: [`contrato/leituras-v3.json`](contrato/leituras-v3.json), [`contrato/comando-v1.json`](contrato/comando-v1.json) · app: [`contrato/app-v1.json`](contrato/app-v1.json) · validação de tipos, faixas e tamanho do lote em [`api/app.py`](api/app.py) |
| Regra com estado, tempo e combinação | Janela de 10 leituras de FC e 5 de movimento, cobertura mínima de 70%, persistência por 2 avaliações, histerese 100/92 bpm, tempo mínimo de 4 s por estado, silêncio de 8 s, e combinação FC + movimento do ESP32 |
| Validade e atrasos | Assinatura do ESP32 com mais de 120 s recebe 401; lote repetido (mesmo `loteId`) é ignorado |
| Arquitetura e diagrama | Diagrama abaixo · fonte em [`docs/arquitetura.mmd`](docs/arquitetura.mmd) · decisões D1 a D37 em [`docs/decisoes.md`](docs/decisoes.md) |
| Autenticação e autorização | ESP32: HMAC-SHA256 com timestamp · painel: sessão com senha em hash scrypt · app: token Bearer de 8 h · vínculo `esp32-borda-01 → patient-0042 → cuidador01` (401 identidade inválida, 403 fora da permissão) |
| Canal protegido | App: só HTTPS, e o Android valida o certificado do túnel Cloudflare (D30) · ESP32: HTTP + HMAC, sem sigilo (D17, ver limitações) |
| Segredos fora do Git | `api/.env` e `produtor/config.h` gerados por [`api/gerar_config.py`](api/gerar_config.py) e ignorados pelo Git · só [`api/.env.exemplo`](api/.env.exemplo) é versionado · o APK não tem chave nenhuma |
| Falha e recuperação | ESP32 em modo local depois de 8 s sem API (tecla `f`) · API marca `DADOS_INSUFICIENTES` · app mostra erro de rede, mantém o último estado e retoma sozinho · API sem banco continua em memória |

### Verificações pedidas → evidência

Os testes automatizados rodam no CI a cada push na `main` ([histórico de execuções](https://github.com/UFG-INF-SSU-2026/Internet-dos-Coisos/actions/workflows/testes.yml)). O detalhe de cada teste e o roteiro do ensaio completo estão em [`docs/verificacao.md`](docs/verificacao.md).

| Verificação | Testes automatizados | Ensaio completo |
|---|---|---|
| Fluxo e contexto | [`test_regra.py`](testes/test_regra.py): movimento no MPU6050 não gera alerta · [`test_app_mobile.py`](testes/test_app_mobile.py): contexto vem do ESP32, o app não envia leituras e reconhece o alerta · [`test_api.py`](testes/test_api.py): ciclos 1 e 2 | [Seção 2.1](docs/verificacao.md#21-fluxo-e-contexto) |
| Persistência | [`test_consolidacao.py`](testes/test_consolidacao.py): gravação de leituras, transições e comandos e consulta ao histórico (banco simulado) | [Seção 2.2](docs/verificacao.md#22-persistência): SQL antes e depois de reiniciar a API |
| Segurança | Token inválido, forjado ou expirado → 401 · outro paciente → 403 · assinatura errada, corpo alterado ou mensagem antiga → 401 · ESP32 não cria comando e cuidador não forja ACK | [Seção 2.3](docs/verificacao.md#23-segurança): certificado do túnel e app recusando `http://` |
| Falha e recuperação | Silêncio do ESP32 → `DADOS_INSUFICIENTES` · lote repetido é ignorado · API reiniciada restaura o estado do banco | [Seção 2.4](docs/verificacao.md#24-falha-e-recuperação): tecla `f`, modo avião, API reiniciada |

### Atendimento ao feedback do Marco 3

Os quatro apontamentos foram implementados no commit `f59a370` (06/11/2026).

| Apontamento | Alteração | Evidência | Situação |
|---|---|---|---|
| WebSocket | `WS /ws/pacientes/{id}` autenticado, em [`api/app.py`](api/app.py) e [`api/templates/painel.html`](api/templates/painel.html) | `test_websocket_precisa_sessao`, `test_websocket_envia_estado_ao_receber_leituras` | Atendido |
| Banco temporal | TimescaleDB com 3 hypertables ([`api/armazenamento.py`](api/armazenamento.py), [`api/sql/timescaledb.sql`](api/sql/timescaledb.sql)) | `test_consolidacao.TestarPersistenciaIntegrada` e consulta SQL depois de reiniciar a API (vídeo) | Atendido |
| Melhorar a simulação | Sensor de pulso simulado ([`produtor/sensor-pulso.chip.c`](produtor/sensor-pulso.chip.c)) com detecção de batimentos no ESP32 (D34); cenários `0`–`4`, `a` e `f` no [`produtor/sketch.ino`](produtor/sketch.ino), com modo local em caso de falha | Serial Monitor e painel (vídeo) | Atendido |
| Transformar em fila | `asyncio.Queue` com consumidor único, deduplicação e 503 quando enche | `test_fila_evidencia_ordem_e_contadores`, `test_fila_processa_e_preserva_estado` | Atendido |

---

## Arquitetura

```mermaid
flowchart TD
    S["Sensor de pulso simulado (onda PPG) + MPU6050"] --> ESP["ESP32 no Wokwi: detecta batimentos, LED/buzzer e modo local"]
    CEL["App Android do cuidador: estado + reconhecer alerta"]
    ESP -->|"Produtor 1: lotes de 3 leituras - HTTP + HMAC"| T["Túnel temporário Cloudflare"]
    ESP -->|"GET comando + POST ack - HMAC"| T
    CEL -->|"login, estado (2 s) - HTTPS + token"| T
    CEL -->|"Produtor 2: reconhecer alerta - HTTPS + token"| T
    T --> API["FastAPI: valida HMAC/token, identidade e vínculo"]
    API --> Q["Fila asyncio.Queue FIFO - 128 lotes do ESP32"]
    Q --> W["Consumidor único + regra.py: estado e contexto"]
    W --> DB["TimescaleDB: leituras / eventos_estado / comandos"]
    W --> WS["WebSocket: evento de estado autenticado"]
    WS --> UI["Painel web do cuidador"]
    DB -->|"GET /api/pacientes/id/historico"| UI
    UI -->|"Produtor 2: reconhecer alerta - sessão"| API
    API -->|"GET do ESP32 retorna comando"| ESP
    ESP -->|"ACK recebido pela API"| API
```

**Distribuição:**
- **ESP32:** só mede, atua (LED e buzzer) e tem uma regra mínima para quando a rede cai (D5, D7).
- **API:** concentra a decisão e os comandos, porque é onde a regra pode ser testada sem simulador.
- **App:** interface do cuidador; produz o comando de reconhecimento.
- **Banco:** gerenciado na nuvem, para os dados sobreviverem ao reinício da máquina da API.

### Rotas

| Rota | Quem chama | Autenticação | Papel |
|---|---|---|---|
| `GET /api/saude` | Qualquer um | Nenhuma (sem dados de paciente) | Diagnóstico |
| `POST /api/leituras` | ESP32 | HMAC + vínculo dispositivo/paciente | Produtor 1: lote de leituras |
| `POST /api/app/login` | App | Usuário e senha do cuidador | Gera o token Bearer (8 h) |
| `GET /api/pacientes/{id}/estado` | App ou painel | Token ou sessão + paciente | Estado, resumo, comando e fila |
| `GET /api/pacientes/{id}/historico` | App ou painel | Token ou sessão + paciente | Histórico (TimescaleDB ou memória) |
| `WS /ws/pacientes/{id}` | Painel | Sessão + paciente | Estado em tempo real |
| `POST /api/pacientes/{id}/comando` | App ou painel | Token ou sessão + paciente | Produtor 2: reconhecer alerta |
| `GET /api/dispositivo/comando` | ESP32 | HMAC + vínculo | Busca o comando pendente |
| `POST /api/dispositivo/comando/ack` | ESP32 | HMAC + vínculo | Confirma a execução |

---

## Como executar

O passo a passo completo está em [`docs/implantacao.md`](docs/implantacao.md). Resumo (PowerShell, na raiz do repositório):

| Ordem | Componente | Comando |
|---|---|---|
| 0 | Ambiente | `py -3 -m venv .venv` e `.\.venv\Scripts\python.exe -m pip install -r marco4\api\requirements-test.txt -r marco4\api\requirements-temporal.txt` |
| 0 | Credenciais | `.\.venv\Scripts\python.exe marco4\api\gerar_config.py` (ou copiar o `.env` do Marco 3) |
| 1 | TimescaleDB | `DATABASE_URL` no `.env`, depois `.\.venv\Scripts\python.exe marco4\scripts\verificar_banco.py` |
| 2 | API | `.\.venv\Scripts\python.exe marco4\api\app.py` |
| 3 | Túnel | `cloudflared tunnel --url http://127.0.0.1:5000` |
| 4 | ESP32 | Cópia privada do Wokwi com `config.h` local, `API_BASE_URL = "http://<túnel>"` |
| 5 | App | Instalar `apk/coisos-cuidador.apk`, informar `https://<túnel>`, `cuidador01` e a senha |

Testes: em `marco4/testes`, rode `python -m pytest -v test_regra.py test_api.py test_melhorias.py test_consolidacao.py test_app_mobile.py test_temporal_real.py` (os 2 do TimescaleDB real são pulados sem `DATABASE_URL`).

---

## Limitações e pendências

Pendências que serão tratadas até a entrega final de 11/12/2026:

| Pendência | Impacto | Justificativa |
|---|---|---|
| TLS no ESP32 | As leituras sintéticas do ESP32 trafegam sem sigilo até a borda da Cloudflare. O HMAC garante integridade e autenticidade, e há replay possível dentro da janela de 120 s | O handshake TLS falhou no sketch do grupo no Wokwi (D17). O app, que é o canal do usuário, já usa HTTPS validado |
| Teste de integração com TimescaleDB real no CI | Detecta incompatibilidades SQL/hypertable antes do ensaio | ✅ PR #6: teste real executado com serviço TimescaleDB no CI (Python 3.10 e 3.12) |
| Testes instrumentados do app | Regressões de layout dependem do ensaio manual | Dois testes Compose (tela de login) no PR #6, rodando em emulador no Actions; a lógica das telas tem 22 testes de unidade na JVM |
| Recuperar o estado e o comando pendente depois de reiniciar a API | A recuperação depende do TimescaleDB disponível; a fila continua volátil | ✅ D35 e testes automatizados no PR #6; restaura leituras, transições e último comando, não a fila (D19); ainda não exercitado no ensaio completo de 27/11, que rodou antes dela |

Outras limitações declaradas:
- **Simulação:** a FC é medida numa onda de pulso sintética (D34), cujo ritmo vem de um potenciômetro ou dos cenários; não é sinal médico. O paciente e o dispositivo são fictícios.
- **Dados pessoais:** nenhum. O app não coleta localização, identidade nem dados de sensores; só consulta o estado e envia o reconhecimento.
- **Celular físico:** o app foi verificado no emulador do Android Studio. O grupo optou por não testar num aparelho real; diferenças de fabricante ou rede móvel não foram observadas.
- **Relógio do ESP32 no Wokwi:** a simulação anda a ~35% do tempo real, e o relógio atrasa. O ESP32 se corrige pelo cabeçalho `Date` da API (D36), que não é autenticado; quem estiver no caminho pode fazê-lo errar a hora e ter as mensagens recusadas.
- **Segurança:**
  - não há limite de tentativas de login;
  - o token não pode ser revogado antes de vencer (D24);
  - a senha do cuidador fica só como hash no `.env`.
  - A chave do ESP32 que ficou versionada em 16/10 (`b419733`) foi removida do Git em 06/11 (`f59a370`), e a chave em uso é diferente.
- **Conectividade:** a URL do túnel gratuito muda a cada reinício. O ESP32 descarta lotes sem rede (D12).
- **Desempenho:**
  - um único processo Uvicorn;
  - fila de 128 itens em memória, com 503 quando enche;
  - o app consulta o estado a cada 2 s.
- **Energia:** o app consulta o estado a cada 2 s enquanto está aberto. Em produção, o alerta chegaria por notificação push, sem polling. O consumo do ESP32 não foi otimizado: ele envia um lote a cada 3 s e consulta comandos a cada 3 s.

---

## Uso de IA

| Ferramenta | Finalidade | Síntese das orientações | Sugestões aproveitadas ou modificadas | Validação |
|---|---|---|---|---|
| Claude Code (Claude Opus 5.5) | Plano do Marco 4; rotas do app na API; regra de contexto; testes; CI com JUnit; esqueleto do app Android; documentação do Marco 4 | Usar o celular como segundo produtor via acelerômetro (depois substituído pela D37); token assinado em vez de chave no APK; descartar leitura atrasada pelo horário de captura; mesma fila FIFO para os dois produtores | Aproveitadas: rotas, testes, CI, app e documentos. Modificado durante o trabalho: o teste de supressão passou a aceitar `DADOS_INSUFICIENTES` nos primeiros lotes, porque a janela ainda não está cheia. Corrigido depois da avaliação: a leitura do celular contava para a persistência de entrada e fazia o alerta voltar em 0 s (commit `a94e70b`). Em 07/12, por decisão do grupo, o envio de movimento pelo app foi removido (D37) | 47 testes da API e 22 do app, locais e no CI (Python 3.10 e 3.12); revisão do grupo; ensaio completo em [`docs/verificacao.md`](docs/verificacao.md) |
| ChatGPT (GPT-6) | PR #6: painel Android nativo, mapeamento dos dados da API, consulta ao histórico, recuperação do snapshot persistido, testes, CI e documentação | Manter a API como fonte de verdade e o app Kotlin/Compose como segundo produtor; restaurar apenas o que o banco efetivamente persistiu | Aproveitadas com HTTPS, Bearer e polling existentes preservados (o acelerômetro da época saiu depois, na D37); a fila não persistida continua volátil | Testes do PR #6 no GitHub Actions e revisão/ensaio do grupo; não declarar validação física antes da execução |
| _Ferramentas usadas nos marcos anteriores_ | _a preencher pelo grupo_ | | | |

O grupo é responsável por compreender, testar e explicar todo o material entregue.

## Contribuições individuais

| Integrante | Contribuição no Marco 4 |
|---|---|
| Felipe Alves (202105026) | _a preencher pelo integrante_ |
| Felipe O Carvalho (202011561) | _a preencher pelo integrante_ |
| Matheus Augusto (202305532) | _a preencher pelo integrante_ |
| Murilo Bernardo (202203524) | _a preencher pelo integrante_ |

---

## Estrutura

| Pasta | Conteúdo |
|---|---|
| [`api/`](api/) | FastAPI, regra (`regra.py`), persistência (`armazenamento.py`, `temporal.py`), painel web |
| [`produtor/`](produtor/) | Firmware do ESP32 para o Wokwi |
| [`mobile/`](mobile/) | App Android do cuidador (Kotlin + Compose) |
| [`apk/`](apk/) | APK instalável |
| [`contrato/`](contrato/) | Contratos JSON do ESP32 e do app |
| [`testes/`](testes/) | Testes automatizados (unittest, executados também com pytest) |
| [`scripts/`](scripts/) | Simulador sem Wokwi, verificador do banco e avaliação (`avaliar.py`) |
| [`docs/`](docs/) | Implantação, verificação, decisões, diagramas, guias e evidências |
