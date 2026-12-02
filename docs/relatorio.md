# Knowledge PokéGraphs

**Disciplina:** Algoritmos e Estrutura de Dados
**Integrantes:** João Miguel de Freitas Sá Barreto e Silva, Talles Pinheiro Lins
**Data:** 03/12/2025

---

## 1. Aplicação escolhida e motivação

O projeto modela o universo Pokémon como um **Knowledge Graph** construído a partir da [PokéAPI v2](https://pokeapi.co/api/v2). A escolha do domínio se justifica por três características que o tornam didaticamente rico:

- **Volume e heterogeneidade de dados**: cada Pokémon possui tipagem (uma ou duas), conjunto de habilidades (incluindo uma oculta), cadeia evolutiva, geração de origem e seis atributos base. São dados naturalmente relacionais, não tabulares.
- **Relações de naturezas distintas**: há relações **hierárquicas** (evolução), **classificatórias** (tipo, habilidade) e **de efetividade** (tabela de tipos do type chart), cada uma com semântica própria — o tipo de heterogeneidade que motiva Knowledge Graphs em vez de bancos relacionais.
- **Alcance controlado**: a Geração 1 (151 Pokémon) é familiar e fechada o suficiente para permitir curadoria manual do escopo sem sacrificar a densidade relacional.

O nome "Knowledge PokéGraphs" sintetiza a proposta: um grafo de conhecimento cujo domínio é a franquia, mas cuja estrutura é um Knowledge Graph no sentido técnico — entidades tipadas, relações rotuladas com semântica explícita e propriedades tanto em nós quanto em arestas.

---

## 2. Base de conhecimento

### 2.1 Ontologia

A ontologia define três tipos de nó e seis predicados, todos validados por um `SCHEMA` executável em `kg.py` e `build_kg.py`:

| Nó | Propriedades | Arestas de saída |
|---|---|---|
| `Pokemon` | `dex_number`, `generation`, `hp`, `attack`, `defense`, `sp_attack`, `sp_defense`, `speed` | `has_type`, `has_ability`, `evolves_to` |
| `Type` | `name` | `double_damage_to`, `half_damage_to`, `no_damage_to` |
| `Ability` | `name` | — |

Três decisões de modelagem merecem destaque:

**(a) Multiplicador de efetividade como propriedade da aresta.** As relações do type chart carregam `multiplier ∈ {2.0, 0.5, 0.0}`. Isso permite que a consulta "melhor tipo atacante contra Pokémon X" seja resolvida como um **produto de multiplicadores** sobre as arestas incidentes nos tipos defensores, em vez de consultar uma tabela pré-calculada. É o exemplo canônico de aresta-com-atributo.

**(b) `is_hidden` e `slot` como propriedades de `has_ability`.** A distinção entre habilidade normal e oculta é modelada como **atributo** da aresta, não como predicado distinto. A escolha reflete que "oculta" é uma propriedade da relação, não uma relação de outra natureza — princípio alinhado à modelagem de Knowledge Graphs. O campo `slot` (1–3) preserva a distinção, na fonte, entre habilidade primária, secundária e oculta.

**(c) `generation` como propriedade, não como nó.** Como o escopo inclui satélites de outras gerações para fechar cadeias evolutivas (ex.: Crobat, Sylveon, Annihilape), a geração varia entre 1, 2, 4, 6, 8 e 9 — tornando-se um filtro útil, não uma constante degenerada.

### 2.2 Escopo e números

A base cobre **151 Pokémon da Geração 1** mais **37 satélites cross-gen** necessários para completar cadeias (identificados automaticamente pelo `fetch.py`, não hardcoded) e as **124 habilidades** por eles referenciadas. A coleta consumiu **784 endpoints** da PokéAPI, todos cacheados em disco.

| Categoria | Quantidade |
|---|---|
| Nós `Pokemon` | 188 |
| Nós `Type` | 18 |
| Nós `Ability` | 124 |
| **Total de nós** | **330** |
| Arestas `has_ability` | 493 |
| Arestas `has_type` | 268 |
| Arestas `evolves_to` | 110 |
| Arestas do type chart | 120 (51 × 2.0, 61 × 0.5, 8 × 0.0) |
| **Total de arestas** | **991** |

Nenhum nó ficou isolado. Exemplo de triplas do grafo (extraídas de `kg.json`):

```
(charizard, has_type, fire)
(charizard, has_type, flying)
(charizard, has_ability, blaze)         {is_hidden: false, slot: 1}
(charizard, has_ability, solar-power)   {is_hidden: true,  slot: 3}
(charmeleon, evolves_to, charizard)
(fire, double_damage_to, grass)         {multiplier: 2.0}
(rock, double_damage_to, fire)          {multiplier: 2.0}
```

### 2.3 Validação

Nenhuma tripla entra no `kg.json` sem passar por `validate(nodes, edges)` em `build_kg.py`, que verifica simultaneamente (i) que origem e destino existem e (ii) que a tripla `(tipo_origem, predicado, tipo_destino)` pertence ao `SCHEMA`. Essa validação é replicada em `KnowledgeGraph.validate()` em `kg.py`. É a diferença operacional entre **curar** uma base de conhecimento e simplesmente **agregar** dados.

---

## 3. Implementação e pipeline

O projeto segue um pipeline em cinco etapas, projetado para que **a demonstração rode offline**:

```
PokéAPI ──fetch.py──▶ data/cache/ ──build_kg.py──▶ data/kg.json ──┬──▶ main.py ──▶ demo terminal
                                                                  │
                                                                  ├──▶ visualizar.py ──▶ figuras .png
                                                                  │
                                                                  └──▶ visualizar_grafo_html.py ──▶ grafo.html
```

**(1) Coleta (`fetch.py`).** Consome a PokéAPI com **cache em disco** e `sleep(0.1)` entre requisições. A execução é incremental: se interrompida, retoma do ponto onde parou. O `log_fetch.txt` registra cada execução (requisições, cache hits, erros), servindo como evidência de rastreabilidade.

**(2) Curadoria (`build_kg.py`).** Transforma o cache bruto em `data/kg.json` seguindo a ontologia. Cada extrator (`extract_types`, `extract_abilities`, `extract_pokemon`, `extract_evolutions`) tem responsabilidade única. A função `add_edge` mantém um conjunto `seen` para garantir idempotência.

**(3) Núcleo (`kg.py`).** Classe `KnowledgeGraph` com representação em **lista de adjacência aninhada** (`dict[origem → dict[relação → dict[destino → props]]]`). As complexidades estão documentadas em cada operação:

| Operação | Complexidade |
|---|---|
| `add_node`, `add_edge`, `get_node` | O(1) médio |
| `remove_node` | O(V + E) |
| `get_neighbors` | O(grau(nó)) |
| `incoming_edges` | O(E) — arestas reversas não são armazenadas |
| `query` | O(E) |
| `find_path` (BFS) | O(V + E) |
| `validate` | O(V + E) |

A decisão de **não armazenar arestas reversas** é um trade-off consciente: economiza memória à custa de O(E) em consultas de entrada. Como o grafo tem 330 nós e as consultas de entrada são raras, a escolha se justifica.

**(4) Demonstração (`main.py`).** Menu interativo com sete consultas, cada uma mapeada a um conceito da ementa:

| Consulta | Conceito |
|---|---|
| Descrever Pokémon | Percurso de vizinhança |
| Caminho evolutivo (BFS) | Busca em largura |
| Tipo mais efetivo contra Pokémon | Produto de multiplicadores sobre arestas |
| Top 5 por atributo | Ordenação sobre propriedade |
| Pokémon que compartilham tipo **e** habilidade | Interseção de vizinhanças |
| Imunidades do type chart | Filtro por predicado |
| Adicionar/remover nó | Operações de escrita (em memória) |

**(5) Visualização (`visualizar.py` + `visualizar_grafo_html.py`).** Seis projeções em `matplotlib`/`networkx`, com o type chart renderizado como **matriz de calor 18×18** — significativamente mais legível que um grafo de 120 arestas. Complementarmente, um grafo interativo em HTML (`vis-network`) permite navegação por zoom, busca e filtragem por tipo. O HTML **não é o grafo canônico**: é uma **projeção de co-ocorrência** que exibe apenas nós `Pokemon`, com arestas `same_type` e `same_ability` derivadas em tempo de visualização. Essas arestas **não pertencem ao `SCHEMA`** e não existem no `kg.json` — a decisão reduz densidade visual sem alterar o modelo canônico. As arestas de co-ocorrência são geradas por **encadeamento** dos membros de cada grupo (`zip(members, members[1:])`), e não por clique completa: um grupo de 40 Pokémon do tipo `water` gera 39 arestas, não 780.

---

## 4. Potenciais de aplicação

O padrão arquitetural do projeto — **consumir uma fonte pública, curar contra uma ontologia, expor consultas algorítmicas** — é diretamente transferível para aplicações reais:

- **Sistemas de recomendação com semântica**: a consulta de interseção tipo+habilidade é uma forma embrionária de "Pokémon semelhantes a X", generalizável para recomendação baseada em atributos relacionais.
- **Motores de consulta tipo SPARQL**: o método `query(source, relation, target)` é uma versão simplificada de busca por padrão de tripla com curingas. O `kg.json` pode ser serializado para RDF/Turtle e consultado com SPARQL, preservando a semântica já modelada.
- **Integração de bases heterogêneas**: a adição de satélites cross-gen sem refatoração do schema ilustra a **flexibilidade estrutural** de Knowledge Graphs — a base cresce sem quebra de contrato.
- **Análise algorítmica sobre grafos**: o cálculo de "melhor counter" combinando multiplicadores de tipo é um exemplo de raciocínio sobre arestas com peso, técnica aplicável a roteamento, planejamento e otimização.

---

## 5. Limitações

**Cobertura parcial.** O grafo cobre 188 dos 1000+ Pokémon existentes. A escolha (Gen 1 + satélites) é justificada pelo escopo, mas implica que consultas envolvendo Pokémon de outras gerações ficam incompletas.

**Tipagem contemporânea ≠ tipagem original.** A PokéAPI usa a tipagem **atual**; Pokémon como Clefairy (`fairy`) e Magnemite (`electric/steel`) refletem tipos que não existiam em 1996. A escolha foi consciente (fidelidade à fonte) e está declarada.

**Egg groups avaliados e excluídos.** Os *egg groups* da PokéAPI foram considerados e descartados por não integrarem o escopo de combate e identidade do projeto. A exclusão é declarada, não omitida.

**Densidade do grafo completo.** Com 330 nós e 991 arestas, o desenho do grafo completo é ilegível como hairball. A solução adotada são **projeções** — type chart como matriz, cadeias evolutivas como floresta, subgrafos bipartidos por tipo ou habilidade, grafo HTML com arestas de co-ocorrência esparsas. A base não é reduzida; a *leitura* é organizada.

**Visualização HTML requer rede.** O `grafo_pokemon.html` carrega `vis-network` via CDN. Em ambiente sem internet, a visualização não abre — mitigado pelo uso local da biblioteca no repositório.

**Grafo em memória.** As operações de adicionar/remover em `main.py` não persistem em `kg.json`. O comportamento é intencional (evita corromper a base durante a demo), mas limita o uso a consulta, não a edição.

---

## 6. Conclusão

O projeto cumpriu os três pilares da especificação: (i) **base de conhecimento** validada contra ontologia explícita, com 330 nós e 991 arestas; (ii) **implementação de manipulação** com complexidades documentadas e operações de leitura, escrita, busca e travessia; (iii) **análise crítica** de potenciais e limitações. A opção por implementar o núcleo com biblioteca padrão — reservando dependências externas para coleta e visualização — privilegiou o entendimento da estrutura sobre a conveniência de bibliotecas prontas, alinhando-se ao objetivo didático da disciplina.