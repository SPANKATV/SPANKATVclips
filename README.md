# SPANKATVclips v0.3.4

Complemento desktop do Creator para marcar e recortar trechos de VOD por voz ou manualmente. Não depende dos créditos da conversa do ChatGPT.

## Comandos curtos do contador
- Iniciar/continuar: grava, rec, timer, time, taimer. Play continua.
- Pausar: pause, pausa, pausou, parou, para de grava, para de gravar, stop.
- Zerar e esconder: delete, deleta.

Somente frases completas da lista são aceitas. Sem sinônimos amplos e sem disparar por palavras parciais no meio da conversa. Grava/rec acionam apenas o contador: não iniciam gravação contínua de vídeo. O contador é transparente, sem moldura, sempre no topo; tela cheia exclusiva pode cobri-lo. Arraste para mover e dê dois cliques para esconder.

## Cortes e edição
Fale Clip ChatGPT e a duração desejada. Ou preencha somente o campo Segundos e clique Preparar clipe. Durante a live, o app marca o intervalo anterior à fala e busca o VOD da mesma transmissão. Aguarda a disponibilização do VOD quando necessário. Não salva o VOD completo: seleciona apenas os segmentos do intervalo solicitado.

O corte original vai para a fila, sem edição automática. O botão Editar aplica opcionalmente o renderizador e as opções do Creator (legendas, fonte/cor, enquadramento, zoom, trilha instalada, thumbnail). A edição reutiliza o mesmo item, sem duplicar a fila. O original é preservado. Após revisar, é possível escolher um canal já conectado no Creator e solicitar envio privado. Voz nunca publica automaticamente. O envio usa prepare_private/publish_youtube e bloqueia duplicidade.

## Instalação
Este pacote ainda requer o Creator instalado ao lado: studio/creator, studio/processor e studio/.venv-studio. Não é um instalador independente para um PC vazio. Copie as pastas sites e spankatvclips para a pasta do projeto Creator e mantenha SPANKATVclips.exe nessa pasta ou numa subpasta. O executável abre uma janela própria.

Requer Windows, WebView2, pywebview, sounddevice, vosk, faster-whisper e dependências de edição do Creator. Modelos oficiais vosk-model-small-pt-0.3 e vosk-model-small-en-us-0.15 em studio/processor/data/models; modelo faster-whisper small local. Esses componentes foram instalados neste PC, mas não são incluídos no ZIP. Modelos: https://alphacephei.com/vosk/models

## Conta e atualizações
Client ID identifica o aplicativo Twitch; não é senha. A conta precisa autorizar uma vez. A sessão fica protegida pelo Windows e pode exigir reconexão se expirar ou for revogada. Cada instalação usa seus próprios dados; credenciais não são distribuídas.

Atualizar verifica o release do GitHub e SHA256 e prepara arquivos para a próxima abertura. Aguarde tarefas de corte/edição terminarem, feche e abra para aplicar. A conexão e os clipes ficam fora do pacote e são preservados.

## Validação e limites
Passaram: testes de comandos exatos/negações, relógio, fila persistente, seleção somente dos segmentos HLS necessários, renderização sintética real, corte sem edição seguido de edição opcional no mesmo item, e envio privado simulado com revisão obrigatória e bloqueio de duplicidade. Uma leitura real de 90 s do VOD foi concluída, renderizada e tecnicamente conferida em 1080x1920/60 fps com áudio. A conferência editorial mostrou reação/menu após o PvP, por isso esse teste foi separado da revisão. O segundo teste foi interrompido a pedido do usuário. Nenhuma postagem real foi realizada nessa atualização.

Reconhecimento de voz não é perfeito nem sem atraso. O modo rápido PT/EN usa Vosk e o Whisper é fallback. Não há garantia de alcance ou monetização. A localização de um evento por data de criação de clipe não garante minuto exato no VOD; não tratar como highlight confirmado sem assistir.

## Próximo chat
Leia este arquivo e os módulos em sites/spankatvclips-web. Preserve dados/contas em spankatvclips/dados e studio/processor/data/creator. O usuário pediu variações explícitas de voz em 29/11. Preserve correspondência da frase inteira e rejeição de conversas, negações e comandos de corte com duração. Não reative captura contínua de vídeo. Edição é opcional. Não declare postagem ou qualidade editorial sem confirmação real.

## Atualização 0.3.2
Todos, Para revisar, Aprovados, Pendências e Enviados usam a mesma classificação e contagem. Preparações/erros não contam como vídeos prontos. Itens duplicados pelo mesmo identificador são contados uma vez. Reprovados são removidos de todos os filtros e seus arquivos exclusivos são apagados; não há aba Reprovados.

Após o YouTube confirmar o ID, privacidade privada e processamento concluído, os arquivos exclusivos locais são removidos. Mantém-se somente o registro de envio e os dados de identificação do trecho para evitar repetição. Arquivos compartilhados com outros cortes são preservados. Se a confirmação estiver pendente ou falhar, as mídias permanecem. A checagem é retomada quando o aplicativo estiver aberto. A limpeza pós-envio foi validada em teste isolado, sem postagem real.

Microfone: nesta instalação a captura está fixada no Microfone USB Audio Device (entrada física mono 16 kHz). Não escolhe Mixagem estéreo, cabos virtuais ou áudio de saída. Se o USB não estiver disponível, mostra erro em vez de trocar silenciosamente para outra entrada. Vazamento acústico/elétrico do fone ainda pode entrar pelo próprio microfone.

## Atualização 0.3.3
Variações explícitas para iniciar/retomar (bora timer, liga o timer, dá play), pausar (segura o timer, pausa aí) e zerar/esconder (reseta, apaga o timer). Lista completa em timer_commands.py. Vamo lá não é comando. Cinco testes passaram, incluindo frases negativas e conversas. Reconhecimento real ainda pode errar; testar com a própria voz.

## Atualização 0.3.4
Pausa o contador ao reconhecer Clip ChatGPT. Aviso transparente abaixo do timer: Preparando, Clipado somente após concluir o corte, ou erro. Adiciona divulgação SPANKATV às descrições dos próximos envios preservando texto e hashtags, sem duplicar o bloco. Reconhecimento rápido aceita reset/zero; reseta depende da transcrição alternativa. Ganho moderado apenas na transcrição local para falas baixas, sem alterar OBS. Seis testes passaram; reconhecimento com voz real ainda exige conferência. Descrições já publicadas não são alteradas automaticamente.
## Atualização 0.3.5 — estado atual
O uso é manual: botões de 30 em 30 segundos até 3 minutos, fonte KICK spanka-tv, edição e fila de revisão. Voz e timer estão desativados. O programa não envia ao YouTube sem revisão e confirmação.

Durante a edição, o detector YuNet local analisa sete quadros da área calibrada da webcam (canto inferior esquerdo na transmissão 16:9). Com rosto em pelo menos quatro amostras, coloca a webcam no painel superior de 600 px e gameplay abaixo em 1320 px, saída 1080x1920. Sem confirmação ou com detector indisponível, preserva o enquadramento configurado. Não usa ChatGPT, créditos ou API de IA para detectar a webcam. Mudanças de posição/tamanho da câmera exigem recalibrar. O renderizador spanka_media.py acompanha o pacote para a atualização funcionar com o Creator instalado.

Verificação: nove testes de pipeline, edição, KICK e HLS passaram; detecção real 7/7 em clipe SPANKATV e 0/7 em fonte sintética sem rosto. Render real de dois segundos conferido em 1080x1920/60 fps. Prévia editorial ainda deve ser assistida antes do envio. Atualizar baixa a versão; feche e abra o programa para aplicar. Prévias antigas não são reeditadas automaticamente.


## Atualização 0.3.8
Webcam: detecta quadros horizontais/verticais nos quatro cantos e procura rostos persistentes na imagem inteira. Enquadra rosto acima da gameplay; sem detecção preserva composição. Player recebe versão da prévia para evitar mostrar arquivo antigo. Reconexão renova token local. Exportação testa NVENC local e usa aceleração quando disponível, com fallback CPU de uma thread. Timer por voz separado dos clipes manuais, com transcrição restrita aos comandos. Nove testes passaram, além de fontes reais e quatro posições de câmera. Prévias antigas e vídeos já enviados não são automaticamente substituídos. A revisão visual continua necessária.

## Jogar sem live e instalar em outro PC
Leia [TUTORIAL-AMIGOS.md](TUTORIAL-AMIGOS.md). Inclui os requisitos reais do Creator, contas próprias e a nova aba de cortes locais (15 segundos a 30 minutos; um ou dois cortes). A aba não inicia gravação automaticamente.

