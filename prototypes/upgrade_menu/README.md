# PROTOTIPO USA E GETTA: menu dei potenziamenti e catalogo della Ferramenta

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/25. Non va unito a `main`.

**Domanda:** come appaiono il menu dei potenziamenti e il catalogo della Ferramenta, come si sceglie e si compra, come restano leggibili a fine partita, come si vede ciò che è al massimo e come si nota la novità dopo un'espansione?

**Avvio** (Godot 4.8): `godot --path prototypes/upgrade_menu`

Stessi dati (SPEC §3.8, §6.3, §8.2, §8.3) e stesse regole (§9.0) per tutte. I prezzi che lo spec non ha ancora (Occhiali 3, Radar 3–5, Hacker, Compratore…) sono inventati.

- **A · Schede:** tutto schermo, sei schede con il numero di novità; aspiratore, granata e Banda sono schede uniche con i loro potenziamenti dentro; la strada è una fila di negozi; ciò che è al massimo si chiude in fondo.
- **B · Parete a colonne:** una colonna per livello del retrobottega con "41 di 46"; le colonne finite diventano strisce sottili.
- **C · Tablet, per prezzo:** il tablet dei Pezzi da montare con una terza scheda; una lista sola: novità, quello che ti puoi permettere, quello a cui stai arrivando (con barra), dal meno caro.

**Tasti:** ← → variante, F potenziamenti/Ferramenta, Tab apri e chiudi, 1–6 salta al momento dopo un'espansione, G più soldi, T compra tutto, N giorno/sera, H nasconde l'aiuto.

Screenshot automatici: `godot --path prototypes/upgrade_menu -- shot` (salva in `screenshots/`).

## Esito

Scelta la **C · Tablet, per prezzo**, per i potenziamenti e per la Ferramenta, con tre aggiunte già nel prototipo:

- si apre anche di giorno, ma solo per guardare (tasto N per provare);
- in cima solo le cose mai viste; i livelli in più restano al loro posto con l'etichetta NUOVO;
- al bancone della Ferramenta si apre lo stesso tablet.

A e B sono rimaste com'erano.
