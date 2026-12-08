# APK do app do cuidador

Gerado a partir de `marco4/mobile` com `gradlew assembleDebug` (ver `../mobile/README.md`).

| Arquivo | Versão | Pacote | SHA-256 |
|---|---|---|---|
| `coisos-cuidador.apk` | 4.0 (versionCode 1), debug | `br.ufg.coisos.cuidador` | `edb9a402ef4130e4c99ffac9c8918db4672d4e0258bfc9a7dfb2efef36a7bc9a` |

Compilado em 08/12/2026, depois do ensaio com o painel (D38): o botão de reconhecer segue a mesma regra da API e do painel, a FC alta em movimento aparece como "explicada pelo movimento" e um alerta já reconhecido tem mensagem própria. Continua só do cuidador, sem o acelerômetro do celular (D37), com a tela principal simples e a tela "Ver detalhes" do PR #6.

A versão de 07/12 (D37) tinha SHA-256 `f8cf1a76978b516d0fee73f8cdbe0303713a612a37a27abfe54165f3c41731c0`. As duas foram assinadas com chaves de debug de máquinas diferentes: para trocar uma pela outra no mesmo aparelho, desinstale antes.

A versão do vídeo, compilada a partir da `main` depois do PR #8 (commit `5d61ff4`), tinha SHA-256 `9b50736c1312a6f9dccb0afa99f56c1275d3dfbe99366d3968fc16af6193bfde` e ainda enviava o movimento do celular.

O ensaio completo de 27/11 (seção 2 da verificação) usou a versão anterior, do commit `2c77e3a` (SHA-256 `ef84dce2a0392dd3e0c5119764b8207f52a7264808dbb36748a53fa3d8a4cd7d`), sem a tela de detalhes.

Assinado com a chave de debug do Android Studio (instalável por `adb install` ou abrindo o arquivo no celular). Permissões: apenas `INTERNET`. Android 8.0 ou mais novo.
