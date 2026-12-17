# PROTOTIPO USA E GETTA: menu dei Pezzi da montare

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/23. Non va unito a `main`.

**Domanda:** come appare e con che tasto si apre il menu dei Pezzi da montare (§6.1)? Come si sceglie un pezzo, come si vedono quantità e macchinari bloccati, come convive con il Catalogo online e con gli altri comandi del retrobottega?

**Avvio** (Godot 4.8): `godot --path prototypes/build_kit_menu`

Stesso retrobottega (livello 3, 10×8 celle) e stesso modo di piazzare (griglia intorno al mirino, anteprima verde/rossa, clic piazza, nastri tenendo premuto, clic destro smonta, R ruota, Q rimette via). Cambia solo il menu (frecce ← →):

- **A · Ruota:** tieni premuto Tab, il mouse sceglie la categoria nell'anello interno e poi il pezzo fuori; lasci Tab e ce l'hai in mano. Un tocco veloce di Tab riprende l'ultimo pezzo. Clic con la ruota aperta compra un pezzo.
- **B · Barra rapida + zaino:** barra 1–8 sempre in basso (anche rotella); Tab apre lo zaino a schede per categoria, con +1 per comprare. Nello zaino passi sopra un pezzo e premi 1–8 per metterlo nella barra.
- **C · Tablet in mano:** Tab tira fuori un tablet sulla destra, lista divisa per livello del retrobottega (i livelli futuri bloccati in fondo); scheda Ferramenta per comprare. Il mondo resta visibile e puoi camminare.

**Altri tasti:** O Catalogo online sì/no, [ ] livello del retrobottega (per vedere i pezzi che si sbloccano), H nasconde l'aiuto, Esc libera il mouse.

Screenshot automatici: `godot --path prototypes/build_kit_menu -- shot` (salva in `screenshots/`).

## Esito

Scelta la **C · Tablet in mano**: Tab tira fuori il tablet, lista per livello del retrobottega con i livelli futuri bloccati in fondo, scheda Ferramenta per comprare con il Catalogo online. A e B sono rimaste com'erano.
