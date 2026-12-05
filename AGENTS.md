# Timer de desligamento para Windows

Stack: Python 3, Tkinter, pystray e Pillow; Windows somente.
Não expõe servidor ou porta de entrada. O teste de conexão usa TCP 1.1.1.1:53.

## Arquivos e fluxo

- `app.py`: GUI ShutdownTimer, monitoramento e integração com comandos Windows.
- `test_app.py`: cinco testes de funções puras, sem ações de sistema.
- `requirements.txt`: dependências de bandeja/imagem.
- `Iniciar.bat`: instalação condicional de requisitos e início via pythonw.
- `setup.sh`: bootstrap em Git Bash; não abre o aplicativo.

A interface agenda ticks e envia a checagem de conexão para uma thread.
Condições iniciam um aviso antes do pedido de desligamento. Não há .env,
banco, serviço persistente, Docker ou build de executável neste repositório.

## Comandos

Git Bash: `./setup.sh`.
PowerShell, na raiz:

```powershell
python -m pip install -r requirements.txt
python -B -m unittest -v test_app
```

Uso manual autorizado: `python app.py`.
Sintaxe do bootstrap em Git Bash: `bash -n setup.sh`.

## Invariantes

- Não abrir a GUI como teste automatizado; pode habilitar operações de sistema.
- Não executar shutdown, taskkill, shutdown /a ou mudar o computador durante revisão.
- Testes novos devem isolar comandos de sistema com mocks e não criar agendamentos.
- Inatividade de CPU e fechamento de PID não provam conclusão bem-sucedida de tarefa.
- O monitor lê metadados de processos, nunca conversas ou credenciais de agentes.
- Não adicionar logs, contas, capturas ou exemplos com dados pessoais ao Git.
- Manter mensagens de uso em português.

Contribuição: [CONTRIBUTING.md](CONTRIBUTING.md).
