# Provenienza delle skill di grafica e audio

| Skill | Fonte | Commit | Licenza |
|---|---|---|---|
| `blender-director`, `cartoon-style`, `prop-artist`, `environment-artist`, `character-artist`, `vehicle-artist`, `godot-export`, `collision-proxy`, `qa-review`, `lod-pipeline` e la cartella comune `references/` | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | `7b6c2b1` | MIT (`LICENSE-blender-skills.txt`) |
| `object-modeling` | [arthur-pedro/blender-object-bundle](https://github.com/arthur-pedro/blender-object-bundle) | `a6a6734` | MIT (`object-modeling/LICENSE`) |
| `godot-audio`, `audio-design`, `performance-optimization` | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | `2edd54a` | Apache 2.0 (`LICENSE-` e `NOTICE-awesome-gamedev-agent-skills.txt`) |
| `canvas-design` | [anthropics/skills](https://github.com/anthropics/skills) | `719bc4d` | Apache 2.0 (`canvas-design/LICENSE.txt`); i font in `canvas-fonts/` sono OFL, ognuno con la sua licenza accanto |

Unica modifica: tolta da `blender-director/SKILL.md` la chiave `role` doppia nell'intestazione.

Le skill sono generiche: su stile, budget di triangoli, materiali e nomi valgono `docs/art-style.md` e `blender/README.md`.
Alcune rimandano a skill dello stesso pacchetto non installate (`materials`, `uv-workflow`, `lookdev`...).

- `lod-pipeline`: i nomi e le percentuali sono solo una guida; per la folla valgono i ~3.000 triangoli della guida di stile.
- `performance-optimization`: prima si misura, poi si cambia una cosa alla volta; aspetto, regole e tick della simulazione non si toccano senza chiederlo. `frame_stats.gd` si usa su una copia o su una scena di prova, non sui salvataggi veri.
- `canvas-design`: è pensata per poster astratti e minimalisti, "non cartoon". Per le carte si usano solo composizione, gerarchia e cura dei dettagli; lo stile resta quello di `docs/art-style.md`.
