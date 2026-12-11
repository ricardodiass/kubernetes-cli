# Kubernetes CLI — Kubernetes Image Inspector

[![CI](https://github.com/ricardodiass/kubernetes-cli/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ricardodiass/kubernetes-cli/actions/workflows/ci.yml)

Ferramenta de linha de comando desenvolvida em Python para consultar Pods em um cluster Kubernetes e exibir as imagens utilizadas pelos contêineres em uma tabela.

O script utiliza o contexto configurado no kubeconfig local e permite consultar todos os namespaces ou limitar a consulta a um namespace específico.

## Funcionalidades

- Lista Pods de todos os namespaces do contexto Kubernetes atual.
- Filtra Pods por namespace com a opção `-n` ou `--namespace`.
- Exibe o nome de cada Pod e as imagens dos contêineres associados.
- Organiza os resultados em uma tabela no terminal.
- Aplica cores aos nomes dos Pods e às imagens para facilitar a leitura.
- Trata erros comuns de kubeconfig, autenticação e autorização com mensagens objetivas.
- Inclui testes automatizados sem exigir conexão com um cluster Kubernetes.
- Executa verificações de estilo e testes pelo GitHub Actions.

> **Escopo atual:** a ferramenta lista os contêineres regulares definidos em `spec.containers`. Não coleta imagens de init containers nem de ephemeral containers. O projeto é uma ferramenta simples de consulta e não altera recursos do cluster.

## Como funciona

1. O cliente Python carrega as credenciais e o contexto do kubeconfig local.
2. A ferramenta acessa a API do Kubernetes usando esse contexto.
3. Sem um filtro, consulta Pods em todos os namespaces.
4. Com `--namespace`, consulta somente o namespace informado.
5. Os nomes dos Pods e as imagens dos contêineres são apresentados em uma tabela.

```mermaid
flowchart LR
    CLI["Script Python"] --> KCFG["Kubeconfig e contexto atual"]
    KCFG --> API["API do Kubernetes"]
    API --> PODS["Pods e contêineres"]
    PODS --> TABLE["Tabela no terminal"]
```

## Tecnologias

| Tecnologia | Utilização |
|---|---|
| Python | Linguagem da ferramenta |
| Kubernetes Python Client | Comunicação com a API do Kubernetes |
| Colorama | Cores no terminal |
| Tabulate | Formatação dos resultados em tabela |
| kind | Criação opcional de cluster local |
| Docker | Runtime utilizado pelo kind |
| Pytest | Testes automatizados |
| Ruff | Análise estática e formatação |
| GitHub Actions | Integração contínua |

## Estrutura do repositório

```text
.
├── kubernetes-get-images.py
├── kubernetes_cli.py
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── config.yml
├── nginx.yml
├── tests/
│   └── test_kubernetes_cli.py
└── .github/
    └── workflows/
        └── ci.yml
```

- `kubernetes_cli.py`: lógica principal da ferramenta e tratamento de erros.
- `kubernetes-get-images.py`: ponto de entrada mantido para compatibilidade com os comandos existentes.
- `requirements.txt`: dependências necessárias para executar a CLI.
- `requirements-dev.txt`: dependências adicionais para testes e qualidade.
- `pyproject.toml`: configurações do Pytest e Ruff.
- `tests/`: testes unitários com simulação da API Kubernetes.
- `.github/workflows/ci.yml`: workflow de integração contínua.
- `config.yml`: configuração de cluster local Kind com um nó control-plane e dois workers.
- `nginx.yml`: manifesto de exemplo que cria um Deployment com um Pod contendo os contêineres Nginx e Alpine.

## Pré-requisitos

- Python 3.10 ou superior.
- Acesso a um cluster Kubernetes.
- `kubectl` instalado e configurado.
- Um kubeconfig válido, normalmente localizado em `~/.kube/config`.

Para utilizar os arquivos de ambiente de desenvolvimento incluídos no projeto, instale também:

- Docker.
- kind.

## Instalação

Clone o repositório:

```bash
git clone https://github.com/ricardodiass/kubernetes-cli.git
cd kubernetes-cli
```

Crie e ative um ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Para executar os testes ou as verificações de qualidade, instale também as dependências de desenvolvimento:

```bash
python -m pip install -r requirements-dev.txt
```

## Configurar o acesso ao cluster

A ferramenta utiliza `config.load_kube_config()`, portanto consulta o kubeconfig local e o contexto atualmente selecionado.

Confira o contexto ativo:

```bash
kubectl config current-context
```

Para listar os contextos disponíveis:

```bash
kubectl config get-contexts
```

Para selecionar um contexto:

```bash
kubectl config use-context NOME_DO_CONTEXTO
```

Também é possível apontar para outro arquivo de configuração definindo a variável `KUBECONFIG` antes de executar o script:

```bash
export KUBECONFIG=/caminho/para/kubeconfig
```

O usuário ou contexto utilizado precisa ter permissão para listar Pods. A consulta de todos os namespaces exige permissão de listagem em escopo de cluster; a consulta por namespace pode utilizar uma permissão limitada àquele namespace.

## Utilização

Execute o script a partir da raiz do repositório.

### Listar Pods de todos os namespaces

```bash
python kubernetes-get-images.py
```

### Listar Pods de um namespace específico

Utilize `-n` ou `--namespace`:

```bash
python kubernetes-get-images.py -n default
```

O comando equivalente com a opção longa:

```bash
python kubernetes-get-images.py --namespace kube-system
```

### Exemplo de saída

A saída é apresentada em formato de tabela. O resultado depende dos Pods existentes no cluster e pode se parecer com:

```text
+----------------------+---------------------------+
| Pods                 | Images                    |
+----------------------+---------------------------+
| nginx-7c5...         | nginx:latest, alpine      |
| coredns-...          | registry.k8s.io/coredns   |
+----------------------+---------------------------+
```

Os nomes e as imagens acima são ilustrativos; os valores reais são obtidos da API do cluster consultado.

## Testes automatizados e qualidade

A suíte usa objetos simulados da API Kubernetes. **Não é necessário iniciar um cluster, configurar kubeconfig ou ter acesso à internet para executar os testes depois de instalar as dependências.**

Execute os testes:

```bash
pytest -q
```

Verifique o código com Ruff:

```bash
ruff check .
ruff format --check .
```

O GitHub Actions executa essas três verificações em pushes e pull requests para `main`, usando Python 3.10 e 3.12.

## Ambiente local de testes com kind (opcional)

O repositório inclui `config.yml` para criar um cluster Kind com três nós: um control-plane e dois workers.

Crie o cluster:

```bash
kind create cluster --name imagens-lab --config config.yml
```

Confira os nós:

```bash
kubectl get nodes
```

A configuração do Kind mapeia as portas 80, 443 e 8080 do control-plane para as mesmas portas do host, utilizando `listenAddress: 0.0.0.0`. Por isso, crie esse cluster apenas em um ambiente de desenvolvimento confiável e verifique as regras de firewall da máquina.

### Aplicar o Deployment de exemplo

O arquivo `nginx.yml` cria um Deployment chamado `nginx`, com um Pod que contém dois contêineres: Nginx e Alpine. O contêiner Alpine permanece em execução por meio do comando `sleep infinity`.

Aplique o manifesto:

```bash
kubectl apply -f nginx.yml
```

Acompanhe os Pods:

```bash
kubectl get pods
```

Consulte as imagens de todos os namespaces:

```bash
python kubernetes-get-images.py
```

Ou limite a consulta ao namespace `default`:

```bash
python kubernetes-get-images.py --namespace default
```

Ao terminar o laboratório, remova o Deployment e o cluster:

```bash
kubectl delete -f nginx.yml
kind delete cluster --name imagens-lab
```

## Permissões e segurança

A ferramenta realiza operações de leitura: consulta Pods e seus dados de especificação. Ela não cria, altera ou remove recursos Kubernetes.

Para o funcionamento, conceda ao usuário da ferramenta somente as permissões necessárias:

- Consulta global: permissão `list` para o recurso `pods` no escopo do cluster.
- Consulta por namespace: permissão `list` para `pods` no namespace correspondente.

Evite utilizar credenciais administrativas permanentes quando uma permissão de leitura restrita for suficiente. Proteja o kubeconfig, pois ele pode conter credenciais de acesso ao cluster.

A ferramenta apresenta mensagens específicas para erros comuns: kubeconfig ausente ou inválido, autenticação recusada (HTTP 401), falta de autorização RBAC (HTTP 403) e namespace inexistente (HTTP 404).

## Solução de problemas

### Erro 401 ou 403 ao consultar Pods

Verifique primeiro se o kubeconfig aponta para o cluster e para o contexto esperados:

```bash
kubectl config current-context
kubectl config get-contexts
```

Confira se a identidade atual pode listar Pods em todos os namespaces:

```bash
kubectl auth can-i list pods --all-namespaces
```

Para uma consulta limitada a um namespace, por exemplo `default`, verifique:

```bash
kubectl auth can-i list pods -n default
```

Se o resultado for `no`, solicite ao administrador do cluster uma permissão RBAC de leitura (`list` para o recurso `pods`) no escopo necessário. A consulta global exige permissão no escopo do cluster; a consulta por namespace pode ser autorizada com uma Role e uma RoleBinding naquele namespace. Evite resolver o problema usando credenciais administrativas permanentes.

### Contexto ou kubeconfig incorreto

Se o comando estiver consultando o cluster errado, selecione o contexto correto:

```bash
kubectl config use-context NOME_DO_CONTEXTO
```

Se precisar usar outro arquivo de configuração, defina `KUBECONFIG` antes de executar a ferramenta:

```bash
export KUBECONFIG=/caminho/para/kubeconfig
```

## Limitações atuais

- Não permite selecionar um contexto por argumento; utiliza o contexto ativo no kubeconfig.
- Não permite filtrar por label, nome de Pod ou Deployment.
- Não exibe status, namespace, nós, tags separadas ou digest das imagens.
- Não inclui init containers nem ephemeral containers.

## Melhorias futuras

- Adicionar filtros por label, nome e tipo de recurso.
- Permitir selecionar o contexto Kubernetes por argumento.
- Exibir namespace, status do Pod e imagens com seus respectivos contêineres.
- Incluir init containers e ephemeral containers na consulta.
- Publicar a ferramenta como pacote instalável com um comando CLI.
- Adicionar filtros por labels e seleção de contexto por argumento.

## Autor

**Ricardo Germano Dias**

- GitHub: [@ricardodiass](https://github.com/ricardodiass)
