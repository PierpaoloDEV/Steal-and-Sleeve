# PROTOTIPO USA E GETTA: il commesso quando rubi

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/6. Non va unito a `main`.

**Domanda:** come si comporta il commesso perché rubare sia teso ma giusto?

**Esito:** tutti e tre i caratteri, mescolati e più numerosi al crescere del negozio (livello 1: solo il Distratto); severità "Proposta"; specchi sopra gli scaffali; cacciata "Accompagnato" la prima volta nella giornata, "Lampo" le successive. Nel prototipo c'è un solo commesso alla volta e il tipo di cacciata si sceglie a mano.

**Avvio** (Godot 4.8): `godot --path prototypes/clerk_theft`

**Tasti:** WASD muovi, Maiusc corri, E ruba, 1-3 carattere, X severità, V segnali, F tipo di cacciata, C prova la cacciata, O occhiali, Tab numeri, R ricomincia.

**Collaudo automatico:** `godot --headless --fixed-fps 60 --path prototypes/clerk_theft -- --bot attento` (oppure `cieco`), e `-- --keys` per i tasti.

Suoni sintetici e provvisori.
