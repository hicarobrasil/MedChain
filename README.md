
## Testes

Na raiz do projeto, com Python 3.12 e o ambiente virtual ativo, execute

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Para executar apenas um módulo, use `python -m pytest app/auth/tests --no-cov`.
Para gerar o relatório HTML, use `python -m pytest --cov-report=html` e abra
`htmlcov/index.html`.

- Cada módulo mantém seus casos em `app/<modulo>/tests/test_<operacao>.py`. Coloque os dados reutilizáveis em `factories.py` no mesmo diretório.
- Use `unittest.TestCase` para testes unitários e as classes de `app/tests/__init__.py` para integração. Chame `super().setUp()` ao personalizar a preparação de cada caso.
- `MedChainDatabaseTestCase` oferece uma sessão SQLite isolada em `self.db_session`. `MedChainAPITestCase` também fornece `self.test_client`. Use `AdminAPITestCase` apenas quando o cenário pressupõe um administrador autenticado.
- `app/conftest.py` configura o ambiente antes da coleta. Execute a suíte pelo pytest.
- Os scripts em `scripts/manual/` acessam serviços reais e ficam fora da coleta. Revise os destinos e as credenciais antes de executá-los.
