# Timer de desligamento para Windows

Aplicativo Python/Tkinter para programar desligamento e acompanhar condições
locais do Windows. Código próprio de Alex Moreira, com atribuição
**Alex Moreira Productions**.

## Requisitos e início rápido

Windows, Python 3 com Tkinter e pip. As bibliotecas pystray e Pillow oferecem o
ícone de bandeja. Em Git Bash no Windows, execute `./setup.sh` para conferir o
runtime e instalar as dependências no Python escolhido pelo comando `python`.
O script não abre o aplicativo nem programa desligamentos.

Depois execute `python app.py`. Alternativamente, dê dois cliques em
**Iniciar.bat**: ele verifica pystray, instala os requisitos se necessário e abre
com pythonw. A instalação de dependências usa internet.

## Funções

- Desligamento após um período escolhido, com aviso prévio cancelável.
- Aviso de falha de conexão ou desligamento após três falhas/na primeira falha.
- Monitoramento dos processos selecionados e espera até todos os PIDs fecharem.
- Detecção aproximada de inatividade de processos Claude Code/Codex por CPU.
- Abertura e encerramento de aplicativos escolhidos pelo usuário.

Ative os gatilhos desejados e clique **Iniciar monitoramento**. A janela vai para
a bandeja. Use **Abrir**, **Cancelar monitoramento** ou **Sair de verdade** pelo
ícone; fechar a janela principal pode apenas ocultá-la.

## Privacidade e limites

O monitoramento usa nomes, PIDs e contadores de CPU dos processos em execução.
Não lê conversas, prompts, arquivos de sessões ou credenciais dos agentes.
A checagem opcional de conexão abre TCP para o endereço público `1.1.1.1:53`;
ela não envia documentos, mas não é um teste completo de acesso à internet:
firewalls podem bloquear esse destino. O aplicativo não é totalmente sem rede.

Fechamento de processo ou inatividade de CPU não comprovam conclusão de uma
tarefa. Confira trabalho não salvo antes de armar qualquer desligamento.
O pedido final usa `shutdown /s /t 0`, sem forçar o fechamento de aplicativos;
o Windows pode impedir o desligamento. **Cancelar** também solicita `shutdown /a`,
que pode cancelar outro desligamento agendado na mesma máquina. O programa não
cria serviço de inicialização nem persiste o monitoramento após encerrar.

## Desenvolvimento e testes

```powershell
python -m pip install -r requirements.txt
python -B -m unittest -v test_app
```

Os cinco testes existentes verificam funções puras, sem desligar o PC ou abrir
a interface. Eles passaram na preparação da publicação; não comprovam o
funcionamento real da bandeja, rede, encerramento de processos ou desligamento.

## Usando com Codex

Leia [AGENTS.md](AGENTS.md) para arquitetura e limites de teste. Não abra a GUI
nem acione desligamento, taskkill ou cancelamento de desligamento sem pedido
específico para a operação real.

## Licença

MIT para o código próprio: [LICENSE](LICENSE). Dependências mantêm suas licenças
em [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
A licença e a atribuição dos commits não garantem aceitação em programas de terceiros.
Contribuições: [CONTRIBUTING.md](CONTRIBUTING.md).
