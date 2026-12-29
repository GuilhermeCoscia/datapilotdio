# Data Pilot

Painel de vendas em Python com um agente de IA integrado em português: você faz uma pergunta sobre os dados e o modelo escolhe qual função Python chamar para responder com números exatos.

> **Regra de ouro:** o Python calcula, a IA só explica.

## O que o Data Pilot faz

O projeto é dividido em camadas, sem framework de agentes:

1. **Camada de Dados**: lê o `sales.csv`, converte datas, padroniza o `status` (minúsculas e sem acentos), remove duplicados e cria as colunas `receita` e `nome_completo`. O arquivo limpo é salvo e lido como `sales_clean.csv` com `;` como separador e `,` como decimal.
2. **Camada de Métricas**: uma função por pergunta de negócio, calculada sempre sobre pedidos concluídos (`status == "concluido"`), exceto a taxa de cancelamento e a verificação de possíveis duplicatas, que consideram a base total.
3. **Painel (`Streamlit` + `Plotly`)**: três menus laterais + botão **Encerrar aplicação** (para encerrar o servidor com segurança):
   - **Painel de Vendas**: cards de receita total, pedidos concluídos, ticket médio e receita média por cliente, filtros por **categoria** e **produto**, gráfico de receita mensal e gráficos de top 5 cidades e top 5 produtos.
   - **Conversa com os Dados**: chat em português conectado ao OpenRouter via *tool calling*.
   - **Adicionar Vendas**: formulário para cadastrar novas vendas diretamente em `sales_clean.csv` (com atualização imediata do painel e do chat).
4. **Agente de IA (`OpenRouter`)**: recebe a lista de ferramentas em JSON Schema, decide qual função chamar e explica em português o resultado retornado pelo Python.

## De onde vêm os dados

O projeto utiliza o arquivo `sales.csv` (gerado pelo notebook `data_pilot.ipynb` caso ainda não exista). A base de vendas contém as colunas: `pedido_id`, `data`, `nome_cliente`, `sobrenome_cliente`, `categoria`, `produto`, `cidade`, `quantidade`, `preco_unitario` e `status`.

## Como instalar e configurar

### 1. Instalar dependências

```bash
pip install pandas plotly streamlit openai python-dotenv
```

### 2. Configurar o `.env`

1. Crie uma conta no [OpenRouter](https://openrouter.ai/) e gere sua chave de API.
2. Copie `.env.example` para `.env`:
   - Windows (PowerShell):
     ```powershell
     Copy-Item .env.example .env
     ```
   - Linux/macOS:
     ```bash
     cp .env.example .env
     ```
3. Preencha o `.env`:
   ```env
   OPENROUTER_API_KEY=sua_chave_aqui
   OPENROUTER_MODEL=openrouter/free
   ```

> **Importante:** nunca versione o `.env`. Apenas o `.env.example` deve ir para o GitHub (o `.env` já está no `.gitignore`).

### 3. Rodar o app

Execute o painel diretamente pelo `app.py` com o Streamlit (não é necessário rodar o notebook novamente):

```powershell
py -m streamlit run app.py
```

*(ou `streamlit run app.py`, dependendo de como o Python está configurado no seu ambiente.)*

O app abrirá em `http://localhost:8501`. Para encerrar o servidor ao finalizar, clique em **Encerrar aplicação** na barra lateral (ou pressione `Ctrl + C` no terminal).

## Ferramentas que o modelo pode chamar

| Ferramenta | Descrição | Parâmetros |
| --- | --- | --- |
| `get_receita_total` | Receita total de pedidos concluídos | `categoria`, `produto`, `data_inicio`, `data_fim` (opcionais) |
| `get_total_pedidos` | Quantidade total de pedidos concluídos | `categoria`, `produto`, `data_inicio`, `data_fim` (opcionais) |
| `get_ticket_medio` | Ticket médio dos pedidos concluídos | `categoria`, `produto`, `data_inicio`, `data_fim` (opcionais) |
| `get_clientes_unicos` | Número de clientes únicos (`nome_cliente` + `sobrenome_cliente`) em pedidos concluídos | `categoria`, `produto` (opcionais) |
| `get_taxa_cancelamento` | Taxa de cancelamento percentual dos pedidos | `categoria`, `produto` (opcionais) |
| `get_receita_media_por_cliente` | Receita média por cliente único | `categoria`, `produto` (opcionais) |
| `get_top_cidades` | Ranking das cidades que mais geram receita | `limite` (padrão `5`), `categoria`, `produto` (opcionais) |
| `get_top_produtos` | Ranking dos produtos mais vendidos por receita e quantidade | `limite` (padrão `5`), `categoria` (opcional) |
| `get_metricas_por_mes` | Métricas mês a mês (receita, pedidos, ticket médio, clientes únicos, receita média por cliente e taxa de cancelamento) | `categoria`, `produto` (opcionais) |
| `get_possiveis_duplicatas` | Agrupa e retorna compras com possíveis duplicatas (mesma data, mesmo produto e mesmo sobrenome do cliente) | nenhum |

## Melhorias escolhidas

Além da base do desafio, foram implementadas as seguintes melhorias:

1. **Nova métrica**: `get_receita_media_por_cliente` (exibida em card no painel e disponível no chat).
2. **Novos gráficos**: Top 5 cidades que mais vendem (`get_top_cidades`) e Top 5 produtos por receita (`get_top_produtos`).
3. **Detalhamento de dados**: inclusão da coluna `produto` e substituição de `cliente_id` por `nome_cliente` e `sobrenome_cliente` em toda a aplicação.
4. **Novas ferramentas no chat**: `get_metricas_por_mes` (consolidado mensal) e `get_possiveis_duplicatas` (detecção de possíveis duplicatas por data, produto e sobrenome).
5. **Cadastro pela interface**: menu **Adicionar Vendas** para inserir novas vendas diretamente em `sales_clean.csv` e botão **Encerrar aplicação** na barra lateral.

## Estrutura do projeto

```text
data-pilot/
├── app.py             # Aplicação Streamlit principal
├── data_pilot.ipynb   # Notebook original com as camadas passo a passo
├── sales.csv          # Dados brutos
├── sales_clean.csv    # Dados limpos (separador ';' e decimal ',')
├── docs/              # Pasta para os prints do projeto
├── .env.example       # Modelo de variáveis de ambiente
├── .gitignore         # Ignora .env e arquivos temporários
└── README.md          # Documentação do projeto
```

## Evidências (prints)

- **Painel de Vendas:**

  ![Painel de Vendas](docs/painel.png)

- **Conversa com os Dados:**

  ![Chat com o agente](docs/chat.png)
