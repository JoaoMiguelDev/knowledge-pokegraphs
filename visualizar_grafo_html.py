"""Generate and open an interactive HTML visualization of the Pokémon graph."""

import argparse
import json
import webbrowser
from collections import defaultdict
from pathlib import Path
from typing import Any

from kg import KnowledgeGraph


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "kg.json"
OUTPUT_PATH = ROOT / "figuras" / "grafo_pokemon.html"

TYPE_COLORS = {
    "normal": "#a8a77a",
    "fire": "#ee8130",
    "water": "#6390f0",
    "electric": "#f7d02c",
    "grass": "#7ac74c",
    "ice": "#96d9d6",
    "fighting": "#c22e28",
    "poison": "#a33ea1",
    "ground": "#e2bf65",
    "flying": "#a98ff3",
    "psychic": "#f95587",
    "bug": "#a6b91a",
    "rock": "#b6a136",
    "ghost": "#735797",
    "dragon": "#6f35fc",
    "dark": "#705746",
    "steel": "#b7b7ce",
    "fairy": "#d685ad",
}

HTML_TEMPLATE = r"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Grafo Pokémon — Knowledge PokéGraphs</title>
  <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
  <style>
    :root {
      color-scheme: dark;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
      background: #0c1220;
      color: #e7edf7;
      font-synthesis: none;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-width: 320px; height: 100vh; overflow: hidden; }
    .app { display: grid; grid-template-columns: 330px minmax(0, 1fr); height: 100vh; }
    aside {
      z-index: 2; overflow-y: auto; padding: 24px 20px;
      background: #111a2b; border-right: 1px solid #26334a;
    }
    h1 { margin: 0 0 7px; font-size: 21px; letter-spacing: -.025em; }
    .subtitle { margin: 0 0 22px; color: #a7b3c8; font-size: 13px; line-height: 1.5; }
    .count { margin: 0 0 18px; color: #c9d4e5; font-size: 13px; }
    .count strong { color: white; }
    .control { margin: 0 0 17px; }
    label, .section-title {
      display: block; margin: 0 0 7px; color: #cbd6e7; font-size: 12px;
      font-weight: 700; letter-spacing: .045em; text-transform: uppercase;
    }
    input, select {
      width: 100%; min-height: 40px; padding: 9px 11px; color: #f2f5fb;
      background: #0c1423; border: 1px solid #34435d; border-radius: 8px;
      outline: none; font: inherit; font-size: 13px;
    }
    input:focus, select:focus { border-color: #7aa8ff; box-shadow: 0 0 0 2px #4778d344; }
    .checks { display: grid; gap: 10px; }
    .checks label {
      display: flex; align-items: center; gap: 9px; margin: 0;
      color: #d3dceb; font-size: 13px; font-weight: 500; letter-spacing: 0;
      text-transform: none; cursor: pointer;
    }
    .checks input { width: 16px; min-height: 16px; margin: 0; accent-color: #89a9ff; }
    .buttons { display: flex; gap: 8px; margin: 18px 0 22px; }
    button {
      min-height: 38px; padding: 8px 11px; color: #f3f6fc; background: #263751;
      border: 1px solid #3c5274; border-radius: 8px; font: inherit; font-size: 12px;
      font-weight: 650; cursor: pointer;
    }
    button:hover { background: #324967; }
    .buttons button { flex: 1; }
    .section { margin-top: 21px; padding-top: 18px; border-top: 1px solid #26334a; }
    .legend { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 7px; }
    .legend-item { display: flex; align-items: center; gap: 7px; color: #c0cbdb; font-size: 11px; }
    .swatch { width: 11px; height: 11px; flex: 0 0 11px; border: 1px solid #ffffff44; border-radius: 50%; }
    .details { color: #aebbd0; font-size: 13px; line-height: 1.6; overflow-wrap: anywhere; }
    .details strong { color: #f3f6fc; }
    .details h2 { margin: 0 0 3px; color: white; font-size: 17px; }
    .details p { margin: 5px 0; }
    .stats { display: grid; grid-template-columns: 1fr auto; gap: 5px 12px; margin-top: 10px; }
    .stats-title { grid-column: 1 / -1; margin-bottom: 2px; color: #f3f6fc; font-weight: 700; }
    .stat-value { color: #f3f6fc; font-variant-numeric: tabular-nums; }
    .hint { margin-top: 16px; color: #8492a8; font-size: 11px; line-height: 1.5; }
    main { position: relative; min-width: 0; min-height: 0; }
    #network {
      width: 100%; height: 100%;
      background-color: #0c1220;
      background-image: radial-gradient(#34415a 0.75px, transparent 0.75px);
      background-size: 24px 24px;
    }
    .status {
      position: absolute; right: 15px; bottom: 12px; padding: 7px 10px;
      color: #aab7ca; background: #111a2bdd; border: 1px solid #293852;
      border-radius: 7px; font-size: 11px; pointer-events: none;
    }
    @media (max-width: 760px) {
      body { overflow: auto; height: auto; }
      .app { grid-template-columns: 1fr; grid-template-rows: auto minmax(65vh, 1fr); height: 100vh; }
      aside { max-height: 42vh; padding: 16px; border-right: 0; border-bottom: 1px solid #26334a; }
      .subtitle { margin-bottom: 12px; }
      .section { margin-top: 14px; padding-top: 12px; }
      .legend { grid-template-columns: repeat(3, 1fr); }
      main { min-height: 58vh; }
    }
  </style>
</head>
<body>
  <div class="app">
    <aside>
      <h1>Grafo Pokémon</h1>
      <p class="subtitle">Explore os Pokémon e suas relações. Arraste os nós, mova o fundo e use a roda do mouse para navegar.</p>
      <p class="count"><strong id="pokemon-count">0</strong> Pokémon · <strong id="edge-count">0</strong> relações</p>

      <div class="control">
        <label for="search">Encontrar Pokémon</label>
        <input id="search" type="search" placeholder="Ex.: pikachu" autocomplete="off">
      </div>
      <div class="control">
        <label for="type-filter">Filtrar por tipo</label>
        <select id="type-filter"><option value="">Todos os tipos</option></select>
      </div>
      <div class="section">
        <span class="section-title">Relações visíveis</span>
        <div class="checks">
          <label><input id="show-evolutions" type="checkbox" checked> Cadeias evolutivas</label>
          <label><input id="show-types" type="checkbox" checked> Pokémon que compartilham tipo</label>
          <label><input id="show-abilities" type="checkbox"> Pokémon que compartilham habilidade</label>
        </div>
      </div>
      <div class="buttons">
        <button id="fit">Ver grafo inteiro</button>
        <button id="reset">Limpar seleção</button>
      </div>

      <div class="section">
        <span class="section-title">Tipos · cor do Pokémon</span>
        <div class="legend" id="legend"></div>
      </div>
      <div class="section">
        <span class="section-title">Detalhes</span>
        <div class="details" id="details">Clique em um Pokémon para ver geração, atributos base, tipos, habilidades e relações.</div>
      </div>
      <p class="hint">As conexões de tipo e habilidade são representadas de forma esparsa, ligando Pokémon relacionados sem sobrecarregar a visualização. As setas indicam evoluções.</p>
    </aside>
    <main>
      <div id="network" role="application" aria-label="Grafo interativo de Pokémon"></div>
      <div class="status" id="status">Preparando visualização…</div>
    </main>
  </div>

  <script id="graph-data" type="application/json">__GRAPH_DATA__</script>
  <script>
    (() => {
      const graphData = JSON.parse(document.getElementById("graph-data").textContent);
      const palette = graphData.palette;
      const pokemonById = new Map(graphData.nodes.map((node) => [node.id, node]));
      const pokemonBySearchName = new Map();
      const normalizedIds = new Map();
      graphData.nodes.forEach((node) => {
        const normalizedId = node.id.toLocaleLowerCase("pt-BR");
        const normalizedLabel = node.label.toLocaleLowerCase("pt-BR");
        normalizedIds.set(node.id, normalizedId);
        if (!pokemonBySearchName.has(normalizedId)) pokemonBySearchName.set(normalizedId, node);
        if (!pokemonBySearchName.has(normalizedLabel)) pokemonBySearchName.set(normalizedLabel, node);
      });
      const nodes = new vis.DataSet(graphData.nodes.map((node) => ({
        id: node.id,
        label: node.label,
        title: node.title,
        group: node.primaryType,
        color: {
          background: palette[node.primaryType] || "#8b96a8",
          border: "#e5edf8",
          highlight: { background: palette[node.primaryType] || "#8b96a8", border: "#ffffff" },
          hover: { background: palette[node.primaryType] || "#8b96a8", border: "#ffffff" }
        },
        borderWidth: 1.5,
        shape: "dot",
        size: 15,
        font: { color: "#f5f7fb", size: 14, face: "Inter, Segoe UI, sans-serif", strokeWidth: 3, strokeColor: "#0c1220" },
        physics: true
      })));
      const edges = new vis.DataSet(graphData.edges.map((edge) => ({
        id: edge.id,
        from: edge.from,
        to: edge.to,
        relation: edge.relation,
        title: edge.title,
        arrows: edge.relation === "evolves_to" ? "to" : "",
        color: { color: edge.relation === "evolves_to" ? "#d28aff" : (edge.relation === "same_type" ? "#526d91" : "#51615b"), opacity: edge.relation === "evolves_to" ? 0.9 : 0.45 },
        width: edge.relation === "evolves_to" ? 2.5 : 1,
        dashes: edge.relation !== "evolves_to",
        smooth: { enabled: true, type: "dynamic" },
        hidden: false
      })));
      document.getElementById("pokemon-count").textContent = graphData.nodes.length;
      document.getElementById("edge-count").textContent = graphData.edges.length;

      const typeFilter = document.getElementById("type-filter");
      graphData.types.forEach((type) => {
        const option = document.createElement("option");
        option.value = type;
        option.textContent = type;
        typeFilter.append(option);
        const item = document.createElement("div");
        item.className = "legend-item";
        const swatch = document.createElement("span");
        swatch.className = "swatch";
        swatch.style.backgroundColor = palette[type] || "#8b96a8";
        const label = document.createElement("span");
        label.textContent = type;
        item.append(swatch, label);
        document.getElementById("legend").append(item);
      });

      const network = new vis.Network(
        document.getElementById("network"),
        { nodes, edges },
        {
          autoResize: true,
          interaction: { hover: true, tooltipDelay: 120, navigationButtons: true, keyboard: { enabled: true }, hideEdgesOnDrag: true },
          nodes: { chosen: true, scaling: { min: 10, max: 22 } },
          edges: { selectionWidth: 2, hoverWidth: 1 },
          physics: {
            enabled: true,
            solver: "forceAtlas2Based",
            forceAtlas2Based: { gravitationalConstant: -95, centralGravity: 0.012, springLength: 145, springConstant: 0.055, damping: 0.48, avoidOverlap: 0.8 },
            stabilization: { enabled: true, iterations: 1400, updateInterval: 100, fit: true },
            minVelocity: 0.75
          }
        }
      );
      network.on("stabilizationProgress", (event) => {
        const percent = Math.round(100 * event.iterations / event.total);
        document.getElementById("status").textContent = `Organizando grafo… ${percent}%`;
      });
      network.once("stabilizationIterationsDone", () => {
        network.setOptions({ physics: false });
        network.fit({ animation: { duration: 650, easingFunction: "easeInOutQuad" } });
        document.getElementById("status").textContent = "Grafo pronto · arraste para navegar";
      });

      function updateVisibility() {
        const selectedType = typeFilter.value;
        const visible = new Set();
        const nodeUpdates = [];
        graphData.nodes.forEach((node) => {
          const matches = !selectedType || node.types.includes(selectedType);
          if (matches) visible.add(node.id);
          nodeUpdates.push({ id: node.id, hidden: !matches });
        });
        const relationVisibility = {
          evolves_to: document.getElementById("show-evolutions").checked,
          same_type: document.getElementById("show-types").checked,
          same_ability: document.getElementById("show-abilities").checked
        };
        const edgeUpdates = [];
        graphData.edges.forEach((edge) => {
          const relationEnabled = relationVisibility[edge.relation];
          edgeUpdates.push({
            id: edge.id,
            hidden: !relationEnabled || !visible.has(edge.from) || !visible.has(edge.to)
          });
        });
        nodes.update(nodeUpdates);
        edges.update(edgeUpdates);
      }

      function showDetails(id) {
        const pokemon = pokemonById.get(id);
        if (!pokemon) return;
        const container = document.getElementById("details");
        container.replaceChildren();
        const heading = document.createElement("h2");
        heading.textContent = `#${String(pokemon.dex).padStart(3, "0")} ${pokemon.label}`;
        const detailLine = (label, values, emptyValue) => {
          const line = document.createElement("p");
          const strong = document.createElement("strong");
          strong.textContent = `${label}: `;
          line.append(strong, document.createTextNode(values.join(", ") || emptyValue));
          return line;
        };
        const typeLine = detailLine("Tipo(s)", pokemon.types, "desconhecido");
        const abilityLine = detailLine("Habilidades", pokemon.abilities, "não informadas");
        const evolutionLine = detailLine("Evolui para", pokemon.evolvesTo, "—");
        const evolvedFromLine = detailLine("Pokémon de origem", pokemon.evolvesFrom, "—");
        const generationLine = detailLine(
          "Geração",
          pokemon.generation == null ? [] : [String(pokemon.generation)],
          "não informada"
        );
        const stats = document.createElement("div");
        stats.className = "stats";
        const statsTitle = document.createElement("strong");
        statsTitle.className = "stats-title";
        statsTitle.textContent = "Atributos base";
        stats.append(statsTitle);
        const statLabels = {
          hp: "HP",
          attack: "Ataque",
          defense: "Defesa",
          sp_attack: "Ataque especial",
          sp_defense: "Defesa especial",
          speed: "Velocidade"
        };
        Object.entries(statLabels).forEach(([key, label]) => {
          const name = document.createElement("span");
          name.textContent = label;
          const value = document.createElement("strong");
          value.className = "stat-value";
          value.textContent = pokemon.stats[key] ?? "—";
          stats.append(name, value);
        });
        container.append(heading, generationLine, stats, typeLine, abilityLine, evolutionLine, evolvedFromLine);
      }

      network.on("selectNode", (event) => showDetails(event.nodes[0]));
      network.on("deselectNode", () => {
        document.getElementById("details").textContent = "Clique em um Pokémon para ver geração, atributos base, tipos, habilidades e relações.";
      });
      ["show-evolutions", "show-types", "show-abilities"].forEach((id) => {
        document.getElementById(id).addEventListener("change", updateVisibility);
      });
      typeFilter.addEventListener("change", updateVisibility);
      document.getElementById("fit").addEventListener("click", () => {
        network.fit({ animation: { duration: 650, easingFunction: "easeInOutQuad" } });
      });
      document.getElementById("reset").addEventListener("click", () => {
        network.unselectAll();
        typeFilter.value = "";
        document.getElementById("search").value = "";
        updateVisibility();
        document.getElementById("details").textContent = "Clique em um Pokémon para ver seus tipos, habilidades e relações.";
        network.fit({ animation: { duration: 650, easingFunction: "easeInOutQuad" } });
      });
      document.getElementById("search").addEventListener("keydown", (event) => {
        if (event.key !== "Enter") return;
        const query = event.currentTarget.value.trim().toLocaleLowerCase("pt-BR");
        if (!query) return;
        const match = pokemonBySearchName.get(query) || graphData.nodes.find((node) =>
          normalizedIds.get(node.id).includes(query)
        );
        if (!match) {
          document.getElementById("status").textContent = "Nenhum Pokémon encontrado";
          return;
        }
        if (typeFilter.value && !match.types.includes(typeFilter.value)) typeFilter.value = "";
        updateVisibility();
        network.selectNodes([match.id]);
        network.focus(match.id, { scale: 1.5, animation: { duration: 550, easingFunction: "easeInOutQuad" } });
        showDetails(match.id);
      });
      updateVisibility();
    })();
  </script>
</body>
</html>
"""


def build_visualization_data(graph: KnowledgeGraph) -> dict[str, Any]:
    """Prepare Pokémon and sparse relationship edges for the browser graph."""
    pokemon_ids = sorted(
        (
            node_id
            for node_id, node in graph.nodes.items()
            if node["type"] == "Pokemon"
        ),
        key=lambda node_id: (
            graph.nodes[node_id]["properties"].get("dex_number", 0),
            node_id,
        ),
    )
    pokemon_set = set(pokemon_ids)
    pokemon_types = {
        pokemon: sorted(graph.adj[pokemon].get("has_type", {}))
        for pokemon in pokemon_ids
    }
    pokemon_abilities = {
        pokemon: sorted(graph.adj[pokemon].get("has_ability", {}))
        for pokemon in pokemon_ids
    }
    nodes = []
    for pokemon in pokemon_ids:
        properties = graph.nodes[pokemon]["properties"]
        types = pokemon_types[pokemon]
        primary_type = types[0] if types else "unknown"
        evolves_to = sorted(
            target
            for target in graph.adj[pokemon].get("evolves_to", {})
            if target in pokemon_set
        )
        evolves_from = sorted(
            edge["source"]
            for edge in graph.incoming_edges(pokemon, "evolves_to")
            if edge["source"] in pokemon_set
        )
        title = f"#{properties.get('dex_number', '?')} {pokemon}"
        if properties.get("generation") is not None:
            title += f"\nGeração: {properties['generation']}"
        if types:
            title += f"\nTipo(s): {', '.join(types)}"
        stat_labels = {
            "hp": "HP",
            "attack": "Ataque",
            "defense": "Defesa",
            "sp_attack": "Ataque especial",
            "sp_defense": "Defesa especial",
            "speed": "Velocidade",
        }
        title += "\n" + " · ".join(
            f"{label}: {properties[stat]}"
            for stat, label in stat_labels.items()
            if properties.get(stat) is not None
        )
        nodes.append(
            {
                "id": pokemon,
                "label": pokemon.replace("-", " ").title(),
                "title": title,
                "dex": properties.get("dex_number", 0),
                "generation": properties.get("generation"),
                "types": types,
                "primaryType": primary_type,
                "abilities": pokemon_abilities[pokemon],
                "stats": {
                    stat: properties.get(stat)
                    for stat in ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")
                },
                "evolvesTo": evolves_to,
                "evolvesFrom": evolves_from,
            }
        )

    edges: list[dict[str, str]] = []
    for pokemon in pokemon_ids:
        for target in graph.adj[pokemon].get("evolves_to", {}):
            if target in pokemon_set:
                edges.append(
                    {
                        "id": f"evolution:{pokemon}:{target}",
                        "from": pokemon,
                        "to": target,
                        "relation": "evolves_to",
                        "title": f"{pokemon} evolui para {target}",
                    }
                )

    for relation, membership, label in (
        ("same_type", pokemon_types, "tipo"),
        ("same_ability", pokemon_abilities, "habilidade"),
    ):
        groups: dict[str, list[str]] = defaultdict(list)
        for pokemon in pokemon_ids:
            for shared_value in membership[pokemon]:
                groups[shared_value].append(pokemon)
        seen_pairs: set[tuple[str, str]] = set()
        for shared_value, members in groups.items():
            members.sort(
                key=lambda pokemon: (
                    graph.nodes[pokemon]["properties"].get("dex_number", 0),
                    pokemon,
                )
            )
            for source, target in zip(members, members[1:]):
                pair = (source, target) if source < target else (target, source)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                edges.append(
                    {
                        "id": f"{relation}:{pair[0]}:{pair[1]}",
                        "from": source,
                        "to": target,
                        "relation": relation,
                        "title": f"{source} e {target} compartilham {label}: {shared_value}",
                    }
                )

    available_types = sorted({type_name for values in pokemon_types.values() for type_name in values})
    palette = {
        type_name: TYPE_COLORS.get(type_name, "#8b96a8")
        for type_name in available_types
    }
    return {
        "nodes": nodes,
        "edges": edges,
        "types": available_types,
        "palette": palette,
    }


def generate_html(graph: KnowledgeGraph) -> str:
    """Return a self-contained HTML document with the graph data embedded."""
    serialized = json.dumps(
        build_visualization_data(graph),
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    return HTML_TEMPLATE.replace("__GRAPH_DATA__", serialized)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help="caminho do arquivo HTML gerado",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="gera o arquivo sem abrir o navegador",
    )
    args = parser.parse_args()

    graph = KnowledgeGraph.load_from_json(DATA_PATH)
    html = generate_html(graph)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    print(f"Visualização gerada: {args.output.resolve()}")
    print(
        f"{sum(node['type'] == 'Pokemon' for node in graph.nodes.values())} Pokémon incluídos."
    )
    if not args.no_open:
        webbrowser.open(args.output.resolve().as_uri())


if __name__ == "__main__":
    main()
