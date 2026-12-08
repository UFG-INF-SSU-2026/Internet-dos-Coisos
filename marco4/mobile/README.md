# App Android do cuidador (Marco 4)

O app é só do cuidador (D37): acompanha o estado do paciente e reconhece o alerta, o que o torna o segundo produtor (comando `RECONHECER_ALERTA`). Ele não envia leituras; o movimento do paciente vem do MPU6050 do ESP32.

Kotlin + Jetpack Compose. Sem bibliotecas de rede extras (`HttpURLConnection` + `org.json`).
O contrato com a API está em [`../contrato/app-v1.json`](../contrato/app-v1.json).

| Arquivo | Papel |
|---|---|
| `Api.kt` | Login → token Bearer; estado; histórico; reconhecer alerta. Só aceita `https://`. |
| `Logica.kt` | Regras sem Android, testadas na JVM: validação da URL, leitura do `/estado`, se o alerta atual já foi reconhecido e os textos da tela. |
| `MainActivity.kt` | ViewModel (consulta a cada 2 s) e as telas: login, estado (simples: estado, FC, movimento, dispositivo e o botão de reconhecer) e detalhes (cobertura, fila, gráfico da FC, transições e histórico do banco, como no painel web). |

## Segurança

- Nenhuma chave no APK. O usuário e a senha do cuidador geram um token assinado pela API, que expira em 8 h e fica só em memória.
- `usesCleartextTraffic="false"`: o app não fala HTTP. A URL do túnel Cloudflare é `https://` e o Android valida o certificado com as CAs do sistema.
- Resposta 401 (token expirado ou inválido) volta para a tela de login.

## Como compilar e gerar o APK

Versões: Gradle 9.9.3 (wrapper no repositório), AGP 9.5.3 com Kotlin embutido, plugin Compose 2.4.21, Compose BOM 2026.09.00, `compileSdk`/`targetSdk` 37 (SDK Platform 37.0), `minSdk` 26.

1. Android Studio → **Open** → pasta `marco4/mobile`. O Studio cria o `local.properties` com o caminho do SDK.
2. Espere o *Gradle sync*. Não atualize o Compose BOM para 2026.11.x sem instalar a SDK Platform 37.1 ou mais nova (o Compose 1.13 exige).
3. **Build → Build App Bundle(s) / APK(s) → Build APK(s)**, ou pela linha de comando, em `marco4/mobile`:
   ```powershell
   $env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
   .\gradlew.bat assembleDebug
   ```
4. Copie `app/build/outputs/apk/debug/app-debug.apk` para `marco4/apk/coisos-cuidador.apk` e faça commit.

## Como usar na demonstração

1. Suba banco → API → túnel (`cloudflared tunnel --url http://127.0.0.1:5000`) → Wokwi.
2. No app, cole a URL `https://….trycloudflare.com`, entre com `cuidador01` e a senha do `.env`.
3. Cenário de FC alta no Wokwi: o estado vai para **ATENCAO** e o botão **Reconhecer alerta** fica ativo.
4. Toque em **Reconhecer alerta**: o ESP32 silencia o buzzer e devolve o ACK; o estado continua **ATENCAO** até a regra encerrar o alerta.
5. Movimento no MPU6050 do Wokwi: o app mostra "Em movimento" (medido pelo ESP32) e o alerta de FC alta é suprimido.

## Limitações conhecidas

- O app faz polling a cada 2 s (não usa o WebSocket do painel).
- Testes de unidade na JVM: `.\gradlew.bat testDebugUnitTest` (22 testes em `app/src/test`, sobre `Logica.kt`). Os instrumentados estão na seção abaixo; os comportamentos de API do app estão cobertos em `marco4/testes/test_app_mobile.py`.

## Testes

- Unitários da lógica: `./gradlew testDebugUnitTest`.
- Interface Compose no emulador: `./gradlew connectedDebugAndroidTest`.
- Build do APK: `./gradlew assembleDebug`.

No emulador com Android API 37, o `espresso-core` precisa ser o 3.7.0 ou mais novo (fixado no `build.gradle.kts`); o 3.5.0 que vem com o `ui-test-junit4` falha com `NoSuchMethodException: InputManager.getInstance`. O `connectedDebugAndroidTest` desinstala o app ao terminar: instale o APK de novo depois.

Os testes instrumentados atuais verificam os campos do login e a recusa de uma URL HTTPS incompleta. Eles não substituem o ensaio com o Wokwi e a API.
