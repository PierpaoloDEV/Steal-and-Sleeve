# PROTOTIPO USA E GETTA: costruire nel retrobottega

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/10. Non va unito a `main`.

**Domanda:** come si piazzano, ruotano e collegano macchinari e nastri nel retrobottega?

**Avvio** (Godot 4.8): `godot --path prototypes/backroom_build`

Stesso retrobottega (livello 3, 10×8 celle da 1,5 m) con una piccola linea già montata
(baia → nastri → scrivania → nastri → cassetta) e una seconda scrivania scollegata.
Cambia solo il modo di costruire:

- **A · Pianta dall'alto:** Tab, camera quasi zenitale, griglia sempre accesa, barra dei Pezzi da montare in basso, nastri stesi trascinando (a L).
- **B · In prima persona:** niente modalità a parte; prendi i pezzi dal bancale Pezzi da montare, la griglia compare intorno a dove guardi, i nastri si stendono tenendo premuto e guardandosi intorno; smontare te lo rimette in mano.
- **C · Plastico:** Tab, camera in prospettiva 3/4 che gira a scatti di 90°, griglia solo intorno al cursore, pannello laterale; i nastri si collegano con clic sulla partenza e clic sull'arrivo, il percorso lo trova il gioco.

**Colli di bottiglia (B):** solo a vista (merce che si accumula, sbustatore che dorme o si guarda intorno, cassetta che si riempie) · icone sulle macchine · mappa del flusso (nastri verdi/rossi, percentuale di lavoro).

**Altri tasti:** ← → modo, R ruota, V svuota le cassette nell'album, +/- velocità degli sbustatori (solo per vedere i colli di bottiglia), H nasconde l'aiuto, Esc libera il mouse.

Collegamenti: una macchina prende da ogni nastro che punta dentro di lei e manda fuori su ogni nastro accanto che non punta dentro di lei.

Screenshot automatici: `godot --path prototypes/backroom_build -- shot` (salva in `screenshots/`).
