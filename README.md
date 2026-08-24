# Monitor de canais do Telegram

O programa verifica mensagens não lidas na inicialização e depois acompanha mensagens novas nos canais configurados. Quando encontrar uma palavra-chave, envia um alerta para `ALERT_CHAT` (por padrão, `Mensagens salvas`).

## Configuração

1. Crie uma API em <https://my.telegram.org>, em **API development tools**, e copie `api_id` e `api_hash`.
2. Crie um ambiente virtual e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Copie `.env.example` para `.env` e preencha `API_ID`, `API_HASH` e `CANAIS`.

`CANAIS` aceita usernames públicos, como `@ofertas`, ou IDs/entidades que sua conta consiga acessar. Separe vários canais por vírgula. Separe `PALAVRAS_CHAVE` por vírgula; o alerta só será enviado quando todos os termos aparecerem na mesma mensagem.

## Execução

```powershell
python monitor_telegram.py
```

Na primeira execução, o Telegram pedirá telefone, código de login e, se houver, a senha da verificação em duas etapas. A sessão fica no arquivo local `monitor_telegram.session`; não compartilhe esse arquivo.

O monitor usa sua conta de usuário e só consegue ler canais dos quais ela participa ou que sejam públicos. Ele precisa ficar em execução para acompanhar mensagens novas.