# PROTOTIPO USA E GETTA: aspiratore e granata

Ticket: [Che sensazione danno aspiratore e granata](https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/9). Non va unito a `main`.

**Domanda:** come si usano e che sensazione danno aspiratore e granata, senza rendere inutile lo stealth?

**Esito:** aspiratore a ritmo costante (Nastro), con le bustine che ondeggiano senza ruotare e il rumore dello spec; vortice che cambia col raggio (Tromba d'aria, Sciacquone, Buco nero); Granata silenziosa a 4 livelli. Se qualcuno la sente: sirena, inseguimento e 7 s per uscire. Se nessuno la sente il negozio resta aperto. Suoni sintetici e provvisori; nel codice restano le varianti scartate (Giri, Boccata), senza tasti.

Avvio: aprire la cartella con Godot 4.8 (`Godot --path prototypes/vacuum_grenade`).

| Tasto | Cosa fa |
|---|---|
| WASD, Maiusc, E | cammina, corri, ruba a mano / svuota nello Scivolo |
| Tasto destro | aspira |
| G | tieni per mirare, rilascia per lanciare |
| Rotella, X | livello aspiratore, silenziatore dell'aspiratore |
| Z | raggio granata (e vortice: tromba, sciacquone, buco nero) |
| V | livelli di Granata silenziosa |
| N | negozio di livello 3 (14x12 m) o 5 (24x18 m, con telecamere) |
| O, Tab, R, Esc | occhiali, numeri, nuova giornata, libera il mouse |

Collaudi automatici: `--headless --fixed-fps 60 -- --bot 3 1` (livello negozio, livello aspiratore da 0), `-- --grenade`, `-- --caught`, `-- --shots <cartella>`.
