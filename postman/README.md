# Testes de API do MedChain

Na raiz do projeto, use Python 3.12 com as dependências de desenvolvimento e Node.js com npm.

```sh
python -m pip install -r requirements-dev.txt
npm install -g newman@6
python -m postman.run
```

O comando inicia uma API local em porta livre, executa a coleção em ordem e encerra a API. Retorna código diferente de zero na primeira falha. O SQLite em memória é descartado ao encerrar. E-mail e revogação no Redis são simulados. A sincronização com blockchain fica desativada.

## Postman Desktop

Execute o servidor a partir da raiz do projeto.

```sh
python -m uvicorn postman.server:app --host 127.0.0.1 --port 18765 --no-access-log
```

Importe `postman/MedChain.postman_collection.json`, selecione **No environment** e execute a coleção inteira pelo **Run collection**, na ordem original. Encerre com Ctrl+C.

Use apenas o servidor local de testes. A rota exclusiva `/test/mail/{email}` entrega o token de confirmação simulado. Cada execução gera um usuário fictício e mantém os tokens em variáveis temporárias.

Os 16 cenários verificam autenticação, validação e bloqueio de acesso anônimo a pacientes, médicos, prontuários e arquivos. O resultado é independente do relatório de cobertura do pytest.
