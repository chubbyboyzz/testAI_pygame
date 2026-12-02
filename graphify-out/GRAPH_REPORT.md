# Graph Report - Demo_gamepy  (2026-12-03)

## Corpus Check
- 23 files · ~22,277 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 220 nodes · 479 edges · 19 communities (6 shown, 13 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 48 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Game Assets and Match Logic
- Unit Entity Rendering
- Python Module Dependencies
- Game Session State
- Combat and Projectile System
- Battlefield UI Rendering
- Gameplay Integration Tests
- Asset Loading and Animation
- Spawner Behavior Tests
- Base Entity Health
- UI Assets and Scenario Design
- Async Game Loop
- Economy and Spawner
- Tiny Swords Assets
- Task 6 UI Integration
- Blue Team Faction
- Red Army Faction

## God Nodes (most connected - your core abstractions)
1. `Unit` - 41 edges
2. `GameSession` - 35 edges
3. `GameRenderer` - 25 edges
4. `GameSessionTests` - 20 edges
5. `CombatSystem` - 19 edges
6. `CombatTests` - 15 edges
7. `SpawnerSystem` - 14 edges
8. `AssetManager` - 13 edges
9. `main()` - 12 edges
10. `Projectile` - 10 edges

## Surprising Connections (you probably didn't know these)
- `GameSession` --uses--> `Meteor`  [INFERRED]
  main.py → entities/projectile.py
- `GameSession` --uses--> `Unit`  [INFERRED]
  main.py → entities/unit.py
- `CombatSystem` --uses--> `Unit`  [INFERRED]
  systems/combat.py → entities/unit.py
- `CombatTests` --uses--> `Unit`  [INFERRED]
  tests/test_combat.py → entities/unit.py
- `GameSessionTests` --uses--> `Unit`  [INFERRED]
  tests/test_main.py → entities/unit.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mini War Gameplay Architecture** — docs_superpowers_plans_mini_war_config, docs_superpowers_plans_asset_manager, docs_superpowers_plans_base, docs_superpowers_plans_unit, docs_superpowers_plans_projectile, docs_superpowers_plans_combat, docs_superpowers_plans_spawner, docs_superpowers_plans_game_session [EXTRACTED 1.00]
- **Task 6 Playable Demo Flow** — docs_superpowers_specs_task_6_game_session, docs_superpowers_specs_task_6_async_loop, docs_superpowers_specs_task_6_scenario_ui, scenario_game_states, docs_superpowers_plans_game_session [EXTRACTED 1.00]
- **Mini War Asset Pipeline** — docs_superpowers_plans_asset_manager, assets_units_tiny_swords_asset_info_tiny_swords_assets, dark_fantasy_readme_dark_fantasy_hd_free_sampler, assets_ui_kit_readme_iron_enamel_ui_kit [INFERRED 0.85]

## Communities (19 total, 13 thin omitted)

### Community 0 - "Game Assets and Match Logic"
Cohesion: 0.07
Nodes (23): Blue/Red Archer Ranger, Blue/Red Lancer Tank, Dark Fantasy HD: Free Sampler, Knight Sprite Asset, Skeleton Warrior Sprite Asset, AssetManager, Base Entity, CombatSystem (+15 more)

### Community 1 - "Unit Entity Rendering"
Cohesion: 0.11
Nodes (3): Unit, SpawnerSystem, UnitTests

### Community 3 - "Game Session State"
Cohesion: 0.15
Nodes (5): FloatingText, GameSession, handle_event(), main(), _start_music()

### Community 4 - "Combat and Projectile System"
Cohesion: 0.18
Nodes (4): Meteor, Projectile, CombatSystem, CombatTests

### Community 10 - "UI Assets and Scenario Design"
Cohesion: 0.40
Nodes (3): Iron & Enamel Pixel Art UI Kit, Pixel-Perfect 9-Slice UI Kit, MENU PLAYING GAME_OVER UI Copy

### Community 11 - "Async Game Loop"
Cohesion: 0.40
Nodes (3): pygame-ce, pygbag, Technical main.py Async Loop

## Knowledge Gaps
- **17 isolated node(s):** `MINI WAR: SIEGE OF THE VALLEY`, `Vệ Binh Thành Xanh`, `Quân Đoàn Đỏ`, `AI Wave Progression`, `Mưa Thiên Thạch Ultimate` (+12 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 49 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Unit` connect `Unit Entity Rendering` to `Python Module Dependencies`, `Game Session State`, `Combat and Projectile System`, `Gameplay Integration Tests`?**
  _High betweenness centrality (0.212) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `Unit` (e.g. with `Projectile` and `GameSession`) actually correct?**
  _`Unit` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `MINI WAR: SIEGE OF THE VALLEY`, `Vệ Binh Thành Xanh`, `Quân Đoàn Đỏ` to the rest of the system?**
  _17 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Game Assets and Match Logic` be split into smaller, more focused modules?**
  _Cohesion score 0.06896551724137931 - nodes in this community are weakly interconnected._
- **Why does `GameSession` connect `Game Session State` to `Unit Entity Rendering`, `Python Module Dependencies`, `Combat and Projectile System`, `Battlefield UI Rendering`, `Gameplay Integration Tests`?**
  _High betweenness centrality (0.156) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `GameSession` (e.g. with `Meteor` and `Unit`) actually correct?**
  _`GameSession` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `Unit Entity Rendering` be split into smaller, more focused modules?**
  _Cohesion score 0.11375661375661375 - nodes in this community are weakly interconnected._