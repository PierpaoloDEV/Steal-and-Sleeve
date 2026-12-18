# PROTOTIPO USA E GETTA: regole dello smistatore programmabile

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/11. Non va unito a `main`.

**Domanda:** come imposta il giocatore le regole dello smistatore senza che sembri programmare?

**Avvio** (Godot 4.8): `godot --path prototypes/sorter_rules`

Stesso smistatore, stesse carte e stesse condizioni; cambia solo il modo di dare le regole (frecce ← →):

- **A · Foglio di frasi:** pannello con una lista di frasi in ordine; vince la prima che va bene. Una riga può avere due condizioni unite da "e". A destra le ultime carte passate e la riga che le ha prese.
- **B · Tre cassette:** pannello con una cassetta per uscita; ci trascini sopra gli adesivi delle carte che vuole. L'ordine è quello delle cassette, l'ultima prende tutto il resto.
- **C · Sportelli sul macchinario:** nessun pannello; i cartelli sopra il nastro sono le regole e si cambiano guardandoli, con rotella e clic.

In tutte e tre il vassoio sotto la carta prende il colore dell'uscita appena lo smistatore decide.

**Altri tasti:** WASD, E apre e chiude il pannello, ↑ ↓ velocità delle carte, Esc libera il mouse.

Le rarità sono gonfiate per vedere carte diverse. Screenshot automatici: `godot --path prototypes/sorter_rules -- shot`.

## Esito

Scelta la **B · Tre cassette**, con il vassoio colorato. Niente "e" fra gli adesivi; tolti gli adesivi del set, della tendenza, "È un originale" e "Originale non ancora duplicato" (nella B ne restano 8; A e C sono rimaste com'erano).
