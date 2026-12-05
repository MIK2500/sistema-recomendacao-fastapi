# 📚 API de Sistema de Recomendação (FastAPI + Docker)

Sistema de recomendação de livros desenvolvido em Python utilizando **FastAPI** para a construção da interface REST, **Scikit-Learn** para o motor de Machine Learning e **Docker / Docker Compose** para containerização e implantação.

O projeto utiliza dados reais do catálogo do **Goodreads** (`goodbooks-10k`) e permite gerenciar usuários, cadastrar novos itens, registrar avaliações em tempo real e obter recomendações personalizadas.

---

## 🏗️ Arquitetura do Projeto

```text
sistema-recomendacao/
├── app/
│   ├── __init__.py
│   ├── main.py           # Rotas e documentação OpenAPI (Swagger) da API
│   ├── database.py       # Gerenciamento do SQLite e carga inicial do CSV (Goodreads)
│   ├── schemas.py        # Validação de dados e contratos JSON com Pydantic
│   └── recommender.py    # Motor de recomendação (TF-IDF + Similaridade de Cosseno)
├── data/
│   ├── books.csv         # Dataset do Goodreads (goodbooks-10k)
│   └── recommender.db    # Banco SQLite gerado automaticamente na inicialização
├── tests/
│   └── test_api.py       # Testes automatizados de integração e unidade
├── Dockerfile            # Receita da imagem Python da aplicação
├── docker-compose.yml    # Orquestração de serviço, portas e volumes persistentes
├── requirements.txt      # Dependências do projeto
└── README.md             # Documentação do projeto
```

---

## 🧠 Modelo de Recomendação e Decisões de Design

### 1. Abordagem: Filtragem Baseada em Conteúdo Dinâmica
Para atender ao requisito de adicionar novos usuários, cadastrar novos itens e atualizar preferências em tempo real via API sem a necessidade de retreinar modelos pesados a cada requisição, optou-se por uma abordagem de **Filtragem Baseada em Conteúdo** utilizando **TF-IDF (Term Frequency-Inverse Document Frequency)** e **Similaridade de Cosseno**:

* **Vetorização de Metadados:** O título e os autores/gêneros de cada livro são combinados e transformados em vetores numéricos por meio do `TfidfVectorizer` (removendo *stop words* em inglês).
* **Perfil Ponderado do Usuário:** Quando um usuário avalia um ou mais livros, o sistema constrói um vetor de perfil único calculando a média ponderada dos vetores TF-IDF dos livros avaliados, utilizando as notas atribuídas (`rating` de `0.5` a `5.0`) como pesos.
* **Cálculo de Similaridade:** A similaridade de cosseno é calculada entre o vetor de perfil do usuário e toda a matriz de itens do catálogo. Itens já avaliados pelo usuário são filtrados, e os `N` itens mais similares são retornados ordenados pelo `score`.

### 2. Tratamento de *Cold Start* (Partida Fria)
Quando um novo usuário é cadastrado e ainda não possui histórico de avaliações, o sistema evita retornar listas vazias aplicando uma estratégia de *fallback* que sugere os itens mais populares do catálogo inicial (com `score: 0.0`) até que o usuário registre sua primeira preferência.

### 3. Persistência com SQLite e Volumes Docker
O uso do **SQLite** aliado a um volume mapeado no `docker-compose.yml` (`./data:/app/data`) garante leveza na execução, ausência de gargalos de conexão entre múltiplos containers e persistência real de novos usuários, livros e avaliações mesmo após reiniciar o container.

---

## 🚀 Como Configurar e Executar

### Pré-requisitos
* [Docker](https://www.docker.com/get-started) e **Docker Compose** instalados e em execução.
* Arquivo `books.csv` (dataset *goodbooks-10k*) posicionado na pasta `data/books.csv`.

### Passo 1: Clonar o repositório
```bash
git clone https://github.com/MIK2500/sistema-recomendacao-fastapi.git
cd sistema-recomendacao
```

### Passo 2: Construir e iniciar o container
Execute o comando abaixo na raiz do projeto:
```bash
docker-compose up --build -d
```
Na primeira inicialização, a aplicação criará automaticamente o banco `data/recommender.db`, importará os livros do arquivo `data/books.csv` e treinará a matriz TF-IDF.

### Passo 3: Acessar a Documentação Interativa (Swagger UI)
Com o container ativo, abra o navegador em:
* **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
* **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🔌 Endpoints da API

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/users` | Cadastra um novo usuário no sistema. |
| `POST` | `/items` | Adiciona um novo livro ao catálogo e atualiza a matriz TF-IDF. |
| `PUT` | `/users/{user_id}/preferences` | Registra ou atualiza a nota (`0.5` a `5.0`) de um usuário para um livro. |
| `GET` | `/users/{user_id}/recommendations` | Retorna os `top_n` livros recomendados para o usuário. |

### Exemplo de Fluxo de Uso (via `curl` ou Swagger)

1. **Criar um usuário:**
   ```bash
   curl -X POST "http://localhost:8000/users" \
        -H "Content-Type: application/json" \
        -d '{"name": "Ana Silva"}'
   ```

2. **Avaliar um livro (ex: `item_id: 1` - *The Hunger Games*):**
   ```bash
   curl -X PUT "http://localhost:8000/users/1/preferences" \
        -H "Content-Type: application/json" \
        -d '{"item_id": 1, "rating": 5.0}'
   ```

3. **Obter recomendações personalizadas:**
   ```bash
   curl -X GET "http://localhost:8000/users/1/recommendations?top_n=5"
   ```

---

## 🧪 Executando os Testes

Para rodar a suíte de testes automatizados (`pytest`) diretamente dentro do container em execução:

```bash
docker exec -it recommender_api pytest
```

---

## 🛑 Encerrando a Aplicação

Para parar e remover os containers criados pelo Docker Compose (mantendo os dados salvos na pasta `./data`):

```bash
docker-compose down
```