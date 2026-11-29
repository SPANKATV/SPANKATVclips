# SPANKATVclips — v0.3.0 (prévia)

Aplicativo Windows para comandos de voz, contador flutuante e preparação de gameplay pelo motor do Creator. Não consome créditos de conversa do ChatGPT.

## Requisitos
Este pacote é um complemento do [Creator](https://github.com/SPANKATV/futuro-oculto-games), ainda não um instalador independente. Use a estrutura do projeto Creator com studio/.venv-studio e studio/creator ao lado. Requer Windows, WebView2, pywebview, sounddevice, faster-whisper, modelo small local e dependências de edição do Creator. O executável busca o motor instalado nas pastas superiores.

Copie as pastas sites e spankatvclips para a pasta do projeto Creator. Coloque o executável nessa pasta ou numa subpasta. Inicie SPANKATVclips.exe. Não copie dados/contas de outra pessoa.

## Uso
- O aplicativo abre uma janela própria e inicia a escuta pelo microfone padrão do Windows.
- Conecte a Twitch pelo botão Entrar com a Twitch. O cadastro de aplicativo é uma vez por instalação/distribuição. A sessão fica protegida pelo Windows no PC; expiração/revogação pode exigir nova autorização.
- Timer: mostra o contador sobre outras janelas e começa. Pausa: pausa preservando tempo. Play: continua. Deleta: zera e oculta o contador; aguarda novo Timer. Não apaga os clipes.
- Clip ChatGPT, 30 segundos: cria clipe nativo Twitch (5–60 s). A Twitch escolhe o intervalo conforme sua API; não há garantia de excluir a fala nesse modo.
- ChatGPT gameplay, 3 minutos: marca os três minutos anteriores à fala detectada, busca o VOD da mesma live, extrai somente esse trecho e edita pelo Creator. Aguarda VOD se ainda não publicado. Exatidão depende da transcrição, do relógio e da disponibilização do VOD.
- As prévias ficam na fila para assistir/aprovar/reprovar. Aprovar registra a revisão no Creator. Revisar e enviar privado permite escolher um canal já conectado no Creator e confirmar o envio manual. A reserva e o upload são os mesmos do Creator, com bloqueio de duplicidade.
- Atualizar: verifica release do GitHub, confere SHA256 e prepara arquivos para a próxima abertura, preservando dados. Atualizações do launcher executável são manuais nesta versão.

A janela sempre no topo funciona sobre aplicativos em modo janela/sem bordas; tela cheia exclusiva pode cobri-la. A página/janela do aplicativo deve permanecer aberta para receber pedidos na fila. O motor usa áudio curto temporário para transcrição, não grava continuamente o vídeo da live. Reconhecimento local possui atraso; nenhum comando tem resposta instantânea garantida.

## Validação
Passaram: sintaxe JS/Python; fluxo de criação de clipe com API simulada; persistência da fila; relógio com pausa/retomada/reset; deduplicação de comandos; servidor HTTP; escuta real do microfone inicializada; janela Timer real exibida; janela desktop inicializada. Não foi validado corte de uma live real com OAuth nesta versão, pois a conta ainda não estava autorizada no motor. Nenhuma postagem foi feita.

## Próximo chat
Leia este README e sites/spankatvclips-web/server.py, desktop.py e dist/app.js. Não declare OAuth/corte/upload funcionando sem teste real. Preserve dados, credenciais e arquivos do Creator. Não substitua o editor por outra heurística. Não remova limites de segurança sem revisar recursos.

## Atualização 0.3.0
Timer agora recebe o comando diretamente do motor, sem depender do polling da interface. Contador sem moldura e com fundo transparente. Reconhecimento rápido Vosk PT/EN separado do Whisper dos cortes, com Whisper como fallback. Requer vosk e os modelos oficiais vosk-model-small-pt-0.3 e vosk-model-small-en-us-0.15 em studio/processor/data/models; instalados neste PC. Não há garantia de atraso zero ou reconhecimento perfeito. Use também contador, cronômetro, iniciar contador, parar contador, continuar contador e apagar contador. Pausa/play/deleta permanecem disponíveis.

Estilo dos clipes permite editar fonte, cor, enquadramento, zoom, legenda, painel e trilha instalada. Usa media.render e with_background_music do Creator; título e thumbnail vêm do gerador clip_headlines do Creator. Envio privado reutiliza contas existentes, revisão e prepare_private/publish_youtube. Teste isolado confirmou revisão obrigatória, privacidade privada e bloqueio de duplicidade, sem postagem real. A API local encontrou dois canais conectados. OAuth Twitch e corte real continuam dependendo da autorização da conta.
