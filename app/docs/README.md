# OBJETIVO DO PROGRAMA 

Essa api tem a finalidade de recber o cpf e data de nascimento, colocar no site da receita federal, resolver o 
captcha solicitado e devolver o cpf da pessoa em arquivo base64. 

## Estrutura de Arquivos 

```text 
api baixar docs receita/
├── app/
│   ├── models/
│   │   ├── __init__.py
│   │   └── model.py               # Valida se enviaram CPF e Data corretos
│   ├── routers/
│   │   └── v1/
│   │       ├── __init__.py
│   │       └── cpf_router.py      # Recebe a chamada HTTP e chama o serviço
│   ├── services/
│   │   ├── __init__.py
│   │   ├── captcha_service.py     # Resolve o hCaptcha usando YOLO
│   │   └── receita_service.py     # Robô Playwright que navega no site
│   ├── utils/
│   │   ├── __init__.py
│   │   └── browser_utils.py       # (Auxiliar) função para dar o clique 
│   ├── __init__.py
│   └── main.py                    # Liga o servidor e conecta a rota
├── venv/                          # Ambiente Virtual (Python)
├── Dockerfile                     # Arquivo para teste em um servidor linux
├── yolov8n.pt                     # (Não apagar!) é como se fosse uma biblioteca para a IA
├── yolov8m.pt                     # (Versão Média - Backup)
├── perfil_chrome_receita/         # (Opcional) Pasta de cache local do Chrome
└── temp_captchas/                 # Pasta onde a IA salva as imagens para ler

``` 
# Arquivos importantes 

## Arquivo Dockerfile 

Receita para criar o ambiente linux isolado e testar se funciona em um servidor linux.

NOTA: Para rodar em LINUX, é necessário simular um monitor, o Xvbf é um monitor virtual. 
Esses dois comandos são colocados no terminal:
docker run -it --rm -p 8000:8000 -v ${PWD}:/app receita-api bash # Acessa o terminal do container
xvfb-run -a uvicorn app.main:app --host 0.0.0.0 --port 8000 # dentro do container, inicia o servidor 

O Dockerfile foi construído na intenção de não precisar fazer isso, de poder rodar com o único comando:
docker run --rm -p 8000:8000 receita-api
pois esse está configurado para limpar as travas do chrome e iniciar o Xvfb automaticamente. 
Mas se ele falhar, os dois comandos inciais funcionam. 

## Arquivo Main

Arquivo em que o servidor é inicializado.

## Arquivo Captcha_service.py

Este módulo implementa uma automação assíncrona para resolver desafios do hCaptcha utilizando:

Playwright: Para interação com o navegador e manipulação de iFrames.
YOLOv8 (Ultralytics): Para reconhecimento de imagem (Visão Computacional) e identificação dos objetos solicitados pelo captcha (especificamente Pássaros e Mouses/Ratos).

2. Dependências e Configuração
As seguintes bibliotecas precisam estar instaladas:
ultralytics
playwright
asyncio
yolov8m.pt: O arquivo de pesos do modelo YOLO (versão Medium) deve estar na raiz do projeto.

3. Variáveis Globais e Inicialização

ID_PASSARO = [14] 
ID_MOUSE = [64]
Descrição: IDs das classes do dataset COCO (usado no treinamento padrão do YOLO).
14: Representa "Bird" (Pássaro).
64: Representa "Mouse" (Rato/Mouse de computador).

Modelo: O código tenta carregar o yolov8m.pt no início. Se falhar, exibe um erro, mas não interrompe a execução imediata (embora vá falhar na hora da predição).

4. Funções
clicar_com_insistencia(locator)
Uma função utilitária projetada para lidar com elementos de UI que podem demorar a responder.

Parâmetros:
locator (Playwright Locator): O elemento onde se deseja clicar.
Retorno: True se o clique for bem-sucedido, False caso contrário.

Lógica:

Tenta clicar até 5 vezes.
Verifica se o elemento está visível antes de clicar.
Usa um delay aleatório (200-500ms) para simular comportamento humano.
Se o clique normal falhar (ex: elemento coberto), tenta force=True.
resolver_hcaptcha(page)

A função principal que gerencia todo o ciclo de vida da resolução do captcha.

Parâmetros:
page (Playwright Page): A página do navegador onde o captcha está localizado.
Retorno: True se o captcha for resolvido/validado, False se falhar ou exceder tentativas.

Fluxo de Execução Detalhado:

Passo 1: Localizar o Checkbox
Itera sobre todos os frames da página procurando pelo seletor #checkbox.
Isso é necessário porque o hCaptcha reside dentro de um iFrame (HTML dentro de HTML).

Passo 2: Clicar no Checkbox
Verifica o atributo aria-checked. Se já for "true", retorna sucesso imediatamente.
Caso contrário, usa clicar_com_insistencia para iniciar o desafio.
Aguarda 4 segundos para o carregamento das imagens (se houver).

Passo 3: Loop de Resolução (Rounds) O hCaptcha geralmente exige múltiplas rodadas de seleção de imagens. O código entra em um loop de 1 a 6 rodadas.
Identificação do Desafio:
Procura pelo frame que contém .prompt-text (o texto da pergunta, ex: "Selecione todos os pássaros").
Se o frame de desafio não aparecer e o checkbox estiver marcado, considera resolvido.
Leitura da Pergunta (Prompt):
Lê o texto do .prompt-text.
Define o alvo (ids_alvo) baseando-se em palavras-chave:
"passaro", "bird", "abrigar" → Busca ID 14.
"mouse", "rato", "usado com" → Busca ID 64.
Processamento de Imagem (YOLO):
Tira um screenshot (.screenshot()) apenas do corpo do iFrame do desafio.
Salva a imagem temporariamente em temp_captchas/.
Executa model.predict com confiança mínima de 0.12.

Ação de Clique:
Itera sobre os resultados do YOLO.
Se a classe detectada corresponder ao alvo:
Calcula o centro da "caixa" (Bounding Box): (x1+x2)/2 e (y1+y2)/2.
Executa o clique nas coordenadas calculadas.

Submissão:
Clica no botão "Próximo" ou "Verificar" (.button-submit).
Verifica se o desafio sumiu e se o checkbox foi validado.

Tratamento de Erros
O código faz uso extensivo de blocos try...except para evitar que o script quebre caso um elemento HTML não seja encontrado ou mude dinamicamente (comum em captchas).

Se ocorrer um erro crítico dentro de uma rodada, ele tenta clicar no botão de submissão "às cegas" para tentar avançar

## Arquivo receita service

A função assíncrona obter_comprovante_receita é responsável por automatizar a interação com o site da Receita Federal do Brasil para consultar a situação cadastral de um CPF.
Ela utiliza a biblioteca Playwright para controlar um navegador (Chromium), preenche os dados do usuário, gerencia a resolução do desafio hCaptcha (via integração com captcha_service) e retorna o comprovante gerado em formato PDF codificado em Base64.


Parâmetros da função
cpf (str): O número do CPF a ser consultado (apenas números ou formatado).
data_nascimento (str): A data de nascimento no formato DDMMAAAA ou DD/MM/AAAA.

Retorno
str: Uma string contendo o PDF do comprovante codificado em Base64 (caso o sucesso seja confirmado).

3. Lógica de Execução Detalhada
Detecção e Adaptação de Ambiente
O código possui uma lógica robusta para determinar se está rodando em um ambiente de desenvolvimento local (Windows) ou em um contêiner (Linux/Docker).

Linux (Docker):
Define flags críticas para evitar crashes do Chromium em ambientes sem interface gráfica ou com pouca memória compartilhada (--no-sandbox, --disable-dev-shm-usage, --disable-gpu).
Não especifica canal de navegador, usando a versão do Chromium instalada na imagem Docker.

Windows:
Utiliza a instalação local do Google Chrome (channel="chrome").

4. Estratégias Anti-Bot (Evasão)
Para evitar que a automação seja bloqueada pela Receita Federal, são aplicados argumentos específicos na inicialização do navegador:
--disable-blink-features=AutomationControlled: Remove a flag que informa aos sites que o navegador está sendo controlado por automação.
ignore_default_args=["--enable-automation"]: Remove a barra de aviso "Um software de teste automatizado está controlando o Chrome".
User-Agent Real: Força o uso de um User-Agent de um navegador Windows comum.

5. Fluxo de Navegação
Inicialização: Abre um contexto persistente apontando para perfil_chrome_receita (para manter cache/sessão se necessário).
Acesso: Navega até a URL pública de consulta de CPF.
Preenchimento:
Aguarda o carregamento do formulário.
Digita o CPF e Data de Nascimento com um leve delay para simular digitação humana.
Realiza um clique fora dos campos (blur) para acionar validações do front-end do site.

6. Resolução de Captcha
Chama a função externa resolver_hcaptcha(page).
Injeção de Token: Após a resolução, executa um script JavaScript (page.evaluate) para injetar manualmente o token de resposta do hCaptcha nos campos ocultos (h-captcha-response e g-recaptcha-response) e dispara eventos de input. Isso garante que o botão de "Consultar" reconheça que o captcha foi resolvido.

7. Validação e Resultado
Após clicar em "Consultar", o script analisa o conteúdo HTML da página resultante:
Sucesso: Se encontrar "Comprovante de Situação", gera um PDF da página (page.pdf) e converte para Base64.
Bloqueio: Se encontrar termos como "Anti-Robô" ou "Denied", levanta erro 429.
Dados Errados: Se encontrar "Dados incorretos", levanta erro 422.

## Arquivo Browser utils

A função clicar_com_insistencia implementa uma estratégia de clique resiliente. Ao contrário do método .click() padrão do Playwright, que falha imediatamente se o botão estiver obstruído (por um loading, um pop-up ou menu), esta função tenta contornar o obstáculo repetidamente antes de desistir.

1. Parâmetros
locator (Playwright Locator): O elemento alvo onde o clique deve ser realizado.
timeout (int): Tempo limite (em ms) considerado para o contexto geral (padrão: 5000ms).

2. Lógica de Resolução de Erros
A função utiliza um loop de 5 tentativas (retries) com estratégias escalonadas:
Tentativa Humanizada: Tenta um clique padrão com um pequeno delay aleatório (200-500ms) para simular o tempo de reação humano.
Tratamento de Obstrução (Overlay):
Se o erro "intercepts pointer events" for capturado, significa que algo (como um spinner de carregamento ou uma cortina escura) está na frente do botão.
Ação: A função pausa por 1 segundo (asyncio.sleep(1)) para dar tempo da obstrução desaparecer e tenta novamente.
Força Bruta (Fallback):
Se ocorrer qualquer outro tipo de erro de interação, a função tenta executar um click(force=True). Isso instrui o Playwright a ignorar as verificações de visibilidade e despachar o evento de clique diretamente no elemento HTML.

3. Retorno
True: Se o clique foi bem-sucedido em qualquer uma das tentativas.
False: Se todas as 5 tentativas falharam.