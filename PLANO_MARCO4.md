# Plano do Marco 4 (entrega em 27/11/2026)

Marque `[x]` conforme cada item for concluído e cite o commit ou PR quando houver.
O artigo está entre os 5 itens obrigatórios **desta** entrega, não só da final.

## 0. Feedback do Marco 3: registro de atendimento

Os quatro apontamentos já foram implementados no commit `f59a370` (06/11). Falta só registrar o atendimento no README do Marco 4.

| Apontamento | Alteração | Evidência | Situação |
|---|---|---|---|
| WebSocket | `WS /ws/pacientes/{id}` autenticado, em `app.py` e `painel.html` | `test_websocket_precisa_sessao`, `test_websocket_envia_estado_ao_receber_leituras` | Atendido |
| Banco temporal | TimescaleDB com 3 hypertables (`armazenamento.py`, `sql/timescaledb.sql`) | `test_consolidacao.TestarPersistenciaIntegrada`, mais consulta SQL depois de reiniciar a API (mostrar no vídeo) | Atendido |
| Melhorar a simulação | Cenários `0–4`, `a` e `f` no `sketch.ino`, com modo local em caso de falha | Serial Monitor e painel (vídeo) | Atendido |
| Transformar em fila | `asyncio.Queue` com um único consumidor, deduplicação e erro 503 quando enche | `test_fila_evidencia_ordem_e_contadores`, `test_fila_processa_e_preserva_estado` | Atendido |

- [x] Colar a tabela acima no `marco4/README.md` (`6cc87df`)

## Trilha A: app Android (a mais crítica)

Código em `marco4/mobile` (Kotlin + Compose). O passo a passo para compilar está em `marco4/mobile/README.md`.

- [x] Esqueleto do projeto Android Studio em `marco4/mobile` (`1f11384`)
- [x] Tela de login: o usuário e a senha do cuidador geram um token, e nenhuma chave fica no APK
- [x] Tela de estado com polling de 2 s: carregando, erro de rede e resultado
- [x] Botão **Reconhecer alerta**
- [x] Acelerômetro envia a intensidade do movimento a cada 2 s (é o segundo produtor)
- [x] Só HTTPS (`usesCleartextTraffic=false`), e o Android valida o certificado do túnel
- [x] Abrir no Android Studio, sincronizar o Gradle e corrigir o que não compilar (o APK compila localmente e no CI)
- [x] ~~Testar num celular real~~: o grupo decidiu não testar em aparelho físico (27/11). Declarado como limitação no README e no artigo; o app foi verificado no emulador contra a URL do túnel
- [x] Gerar o APK e salvar em `marco4/apk/coisos-cuidador.apk`
- [x] Tirar prints das telas (login, estado NORMAL, ATENCAO, erro de rede) no emulador: `marco4/docs/evidencias/app/`
- [x] Testar o APK junto com o Wokwi: no emulador, com o acelerômetro simulado (ensaio completo de 27/11)
- [x] Interface do app mais simples (estado em destaque, FC grande, quadros de movimento e dispositivo, botão só com alerta)
- [x] Junção com o PR #6: a interface simples é a tela principal, e o painel do PR #6 virou a tela "Ver detalhes"; decisão do relógio do ESP32 renumerada para D36
- [x] Sugestão do professor: o potenciômetro deixou de ser o sensor; FC medida numa onda de pulso simulada (chip `sensor-pulso`), com detecção de batimentos no ESP32 (D34)

## Trilha B: API, testes e CI ✅ (PR #3, merge `6f1a443`)

- [x] Copiar `marco3/` para `marco4/`, sem `.env` nem `config.h` (`78e04df`)
- [x] `POST /api/app/login`, que devolve o token Bearer (8 h) (`dddf3d3`)
- [x] `POST /api/app/leituras`: movimento com `capturadoEmMs`; leitura atrasada, adiantada ou fora de ordem recebe 422
- [x] Token aceito nas rotas de estado, histórico e comando
- [x] Leituras do celular na mesma fila FIFO do ESP32
- [x] Mudança de contexto: movimento do celular suprime o alerta de FC alta (`razao = movimento_no_celular`)
- [x] Contrato `marco4/contrato/app-v1.json`
- [x] Teste: token inválido, forjado ou expirado devolve 401 (`0b62167`)
- [x] Teste: acesso a outro paciente devolve 403
- [x] Teste: leitura do celular atrasada é rejeitada
- [x] Teste: movimento do celular suprime o alerta
- [x] CI com caminhos `marco4/`, todos os módulos (inclusive `TestarCredenciaisPrivadas`) e relatório JUnit como artefato (`b6aadae`)
- [x] CI verde em Python 3.10 e 3.12 (42 testes)
- [x] Correção da regra encontrada na avaliação: o celular não acelera o alerta nem tira o paciente do silêncio, com 2 testes de regressão (`a94e70b`, 44 testes)

## Trilha C: documentação e evidências (`395c8e1`, `386e895`, `6cc87df`)

- [x] `marco4/README.md` reescrito para o Marco 4, apontando para cada entrega
  - [x] As três tabelas no estilo do swifties (itens obrigatórios, requisitos mantidos, verificações → evidência)
  - [x] A tabela de feedback (seção 0)
  - [x] Link do relatório JUnit do CI
  - [x] README da raiz aponta para o Marco 4
  - [x] Atualizar a situação dos itens 1 (APK) e 5 (artigo) quando ficarem prontos
- [x] `marco4/docs/implantacao.md`
  - [x] Versões (Python, FastAPI, TimescaleDB, cloudflared, Android)
  - [x] Ordem de execução: banco → API → túnel → Wokwi → app
  - [x] Credenciais de teste: como gerar com `gerar_config.py`, sem publicar a senha
  - [x] Configuração do banco (`DATABASE_URL`, `sql/timescaledb.sql`)
- [x] `marco4/docs/verificacao.md` com as 4 verificações do PDF, no formato do pequi
  - [x] Evidência da suíte em `docs/evidencias/testes-api.txt`
  - [x] Preencher a coluna **Registro** do ensaio completo (seção 2): ensaio de 27/11 com TimescaleDB, Wokwi, túnel e emulador
- [x] Limitações declaradas (segurança, conectividade, desempenho, energia, simulação, dados pessoais)
  - [x] O ESP32 continua em HTTP com HMAC, porque o Wokwi não completa HTTPS (decisão D17)
  - [x] A chave versionada em 16/10 já foi trocada (conferido: a chave do `.env` atual é diferente)
  - [x] O app faz polling, não WebSocket
  - [x] O celular do cuidador faz o papel do sensor de movimento do paciente na demonstração
- [x] Declaração de uso de IA (Marco 4)
  - [ ] O grupo completa a linha das ferramentas usadas nos marcos anteriores
- [ ] Contribuições individuais dos 4 integrantes (a tabela existe no `marco4/README.md`; cada um preenche a sua)
- [x] Atualizar `docs/decisoes.md` com as decisões do Marco 4 (D23 a D31)
- [x] Diagrama atualizado com o app (`docs/arquitetura.mmd`, renderizado no README)
  - [x] Regenerar `docs/visuais/arquitetura-final.svg` a partir do `.dot` (precisa do Graphviz: `dot -Tsvg arquitetura-final.dot -o arquitetura-final.svg`)

## Trilha D: artigo de 10 a 15 páginas

- [x] Estrutura e template definidos (LaTeX, layout no estilo SBC, 14 páginas)
- [x] Introdução e fundamentação, com 15 referências
- [x] Arquitetura com os dois produtores e a fila (Figura 1) e diagrama de estados (Figura 2)
- [x] Implementação: ESP32, API, regra, validade, banco temporal, segurança, app
- [x] Segurança: HMAC no dispositivo, sessão e token, autorização por paciente
- [x] Avaliação: testes, CI e medições de `scripts/avaliar.py`, incluindo o defeito encontrado e corrigido
- [x] Limitações e trabalhos futuros
- [x] PDF em `marco4/docs/artigo.pdf`
- [ ] Revisão do grupo (texto, autores, eventuais e-mails)
- [x] Ensaio do app no emulador no artigo (Seção 6.6, figura com 4 telas; artigo com 15 páginas, no limite)
- [x] Ensaio do ESP32 no Wokwi do VS Code com o app (D32, D33) e sensor de pulso (D34) no artigo (Seção 6.7; ainda 15 páginas)
- [x] Resultados do ensaio completo (Wokwi, banco, túnel e app no emulador) no artigo, Seções 6.6 e 6.7; ainda 15 páginas

### Complemento técnico do PR #6 (em validação)

- Painel Android nativo ampliado com gráfico de FC, cobertura, fila FIFO, persistência, histórico e ciclo do comando.
- Na inicialização, a API reconstrói janela recente, histórico de transições e último status de comando a partir do TimescaleDB.
- A fila FIFO, contadores da sessão e movimento momentâneo do celular continuam voláteis; não são persistidos.
- Foram acrescentados testes de reinício, integração com TimescaleDB real e testes instrumentados Compose. Marcar como concluídos somente depois do CI e da revisão do grupo.

## Fim do dia: todos juntos

- [x] Ensaio do fluxo completo: banco → API → túnel → Wokwi → app → alerta → balançar o celular → reconhecer alerta (27/11, com o emulador; 4 defeitos achados e corrigidos, D36)
- [ ] Vídeo de até 15 min com os 4 integrantes
- [ ] Link do vídeo no README
- [ ] Tag `marco4` no commit entregue (`git tag marco4 && git push origin marco4`)
- [ ] Entrega

## Pendências declaradas para 11/12

Vão para o README com impacto e justificativa, como o PDF permite.

- [ ] TLS no ESP32
- [x] Teste de integração com TimescaleDB real no CI (PR #6: integração test_temporal_real.py; CI verde em Python 3.10 e 3.12).
- [x] Testes de unidade do app na JVM (18 na época, 22 hoje; CI verde com APK debug como artefato)
- [x] Testes instrumentados de interface do app (2 testes Compose do PR #6; o job do emulador falhava por falta de KVM no runner; com o KVM liberado, passaram no CI do PR #8).
- [x] Recuperar o estado e o comando pendente quando a API reinicia (D35, teste do ciclo de reinício e restauração do TimescaleDB passaram no CI; ensaio manual com banco continua no roteiro 2.5).

## Revisão de 07/12/2026: app só do cuidador (D37)

Decisão do grupo antes da apresentação final: o app deixa de enviar o movimento do celular. Os itens acima sobre o acelerômetro do celular (Trilhas A, B e C, complemento do PR #6 e "Fim do dia") ficam como histórico da entrega de 27/11.

- [x] API sem a rota `POST /api/app/leituras` e sem o contexto do celular na regra; testes ajustados (`0cdd921`, 46 testes)
- [x] App sem acelerômetro; APK gerado de novo (`058a17f`, 20 testes de unidade)
- [x] `avaliar.py` mede o ciclo de reconhecimento e o contexto pelo MPU6050 (`1bd3740`)
- [x] Documentação: README, implantação, verificação, decisões (D37), diagramas e roteiro do vídeo (`e13c897`)
- [x] Artigo revisto e PDF recompilado (`3e0d894`)
- [ ] Rodar `avaliar.py` de novo com o notebook na tomada e atualizar a Tabela de latência do artigo e o slide 11
- [ ] Ensaio rápido com o APK novo (Wokwi + API + emulador) antes da apresentação de 11/12
- [ ] CI verde no PR desta revisão

## Revisão de 08/12/2026: ensaio do app com o painel (D38)

- [x] Ensaio local com APK novo, painel, túnel e ESP32 simulado (verificação, "Ensaio de 08/12/2026")
- [x] Um reconhecimento por alerta na API e no painel, igual ao app (D38, 47 testes da API)
- [x] App: FC alta em movimento não aparece como "dentro do esperado"; mensagem de alerta já reconhecido (22 testes de unidade)
- [x] Testes instrumentados rodando também no emulador API 37 (`espresso-core` 3.7.0)
- [x] Restos da D37 nos documentos: contagens, roteiro do vídeo, D35, prints do README, comentário do CI
- [ ] Recompilar `artigo.pdf` (o `.tex` já tem 71 testes, 47 e 22, e as três telas do app)
- [ ] Ensaio com o Wokwi de verdade antes da apresentação de 11/12
