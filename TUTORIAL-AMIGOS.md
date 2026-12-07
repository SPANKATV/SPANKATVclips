# Usar o SpankaClips em outro PC

## Antes de começar

Este repositório é um complemento do Creator, não um instalador independente. Requer Windows, Python, FFmpeg e o projeto Creator instalado com `studio/creator`, `studio/processor` e `studio/.venv-studio`. Se essas pastas não existem, conectar uma conta não será suficiente para editar. Não copie a pasta de dados do SPANKATV para outro PC.

Estrutura esperada:

```text
projeto/
  studio/creator/
  studio/processor/
  studio/.venv-studio/Scripts/python.exe
  sites/spankatvclips-web/
  spankatvclips/
```

Com o ambiente do Creator pronto, execute da pasta `projeto`:

```powershell
.\studio\.venv-studio\Scripts\python.exe sites/spankatvclips-web/desktop.py
```

As dependências incluem pywebview/WebView2, requests, yt-dlp, faster-whisper, sounddevice e vosk. Os modelos de voz não são distribuídos aqui. O uso manual não precisa dos créditos do ChatGPT. O motor usa CPU/GPU e disco locais.

## Conectar suas próprias contas

1. Twitch: em **Conexão Twitch**, abra a configuração inicial e informe o Client ID do SEU aplicativo em https://dev.twitch.tv/console/apps. Cadastre exatamente o redirecionamento exibido e autorize a SUA conta. Client ID não é Client Secret. Não compartilhe tokens.
2. YouTube: **Conectar YouTube** abre a configuração de contas. Configure seu próprio cliente OAuth oficial no Creator e conclua a autorização no Google. Confira o nome do canal antes de enviar. Não use as credenciais do dono deste repositório.
3. Kick: esta versão contém caminhos específicos de `spanka-tv` e depende do acesso ao player/DVR. Para outro canal, o próximo chat precisa parametrizar e testar essas rotas antes de prometer captura funcional. Não basta trocar a Twitch no campo da tela.

Os dados de sessão ficam fora do pacote. Nunca envie `dados/`, `data/`, bancos SQLite, arquivos `.credential`, cookies, `.env` ou chaves OAuth ao GitHub.

## Jogar sem abrir live

1. No OBS, use **Iniciar gravação** antes de jogar. Este modo não inicia OBS nem grava sozinho.
2. Anote os horários das jogadas no tempo da gravação. Pare a gravação antes de importar; arquivos ainda abertos podem estar incompletos.
3. Na aba **Jogar sem live**, cole o caminho completo do MP4/MKV/MOV/WebM.
4. Informe o início em segundos ou `hh:mm:ss`.
5. Escolha de 15 em 15 segundos até 3 minutos, ou 5, 10, 15 ou 30 minutos. Escolha um corte ou dois consecutivos.
6. Prepare e acompanhe em **Meus clipes**. O original é preservado. A edição é opcional e o envio depende de revisão.

A 6.000 kbps de vídeo + 160 kbps de áudio, 5 minutos ocupam cerca de 231 MB. É uma estimativa, não uma medição do seu OBS. Cortes ocupam espaço adicional e podem variar de tamanho devido à codificação. Separar um vídeo em dois não reduz o total da gravação.

## Para o próximo chat

Leia este tutorial e o README. Confira dependências e contas deste PC. Preserve arquivos de origem, sessões e fila. Não distribua credenciais nem reutilize o canal do SPANKATV. Não publique automaticamente. Não declare captura Kick corrigida sem teste pelo serviço HTTP e um corte real até `ready`. No modo local, testar um arquivo conhecido até `ready`, confirmar duração e preservação do original. O teste automatizado `test_offline.py` usa vídeo sintético: comprova recorte local, não captura de uma live.

Os botões de live continuam limitados a três minutos nesta versão. As opções longas ficam exclusivamente na aba de gravação local.
