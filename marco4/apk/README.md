# APK do app do cuidador

Gerado a partir de `marco4/mobile` com `gradlew assembleDebug` (ver `../mobile/README.md`).

| Arquivo | Versão | Pacote | SHA-256 |
|---|---|---|---|
| `coisos-cuidador.apk` | 4.0 (versionCode 1), debug | `br.ufg.coisos.cuidador` | `f8cf1a76978b516d0fee73f8cdbe0303713a612a37a27abfe54165f3c41731c0` |

Compilado em 07/12/2026 depois da decisão D37: o app é só do cuidador e não usa mais o acelerômetro do celular. Mantém a tela principal simples e a tela "Ver detalhes" do PR #6.

A versão do vídeo, compilada a partir da `main` depois do PR #8 (commit `5d61ff4`), tinha SHA-256 `9b50736c1312a6f9dccb0afa99f56c1275d3dfbe99366d3968fc16af6193bfde` e ainda enviava o movimento do celular.

O ensaio completo de 27/11 (seção 2 da verificação) usou a versão anterior, do commit `2c77e3a` (SHA-256 `ef84dce2a0392dd3e0c5119764b8207f52a7264808dbb36748a53fa3d8a4cd7d`), sem a tela de detalhes.

Assinado com a chave de debug do Android Studio (instalável por `adb install` ou abrindo o arquivo no celular). Permissões: apenas `INTERNET`. Android 8.0 ou mais novo.
