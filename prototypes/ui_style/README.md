# PROTOTIPO USA E GETTA: stile grafico di menu e HUD

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/35. Non va unito a `main`.

**Domanda:** che aspetto comune hanno HUD, tablet, resoconto serale e menu (caratteri, colori, cornici, animazioni dei numeri), così che tutte le schermate sembrino dello stesso gioco?

**Avvio** (Godot 4.8): `godot --path prototypes/ui_style`

Stessi dati finti per tutti e tre gli stili; il contenuto delle schermate (§10, §5.5, §9.0, §12.5) è già deciso, qui cambia solo l'aspetto.

- **A · Cartoleria:** carta, post-it e nastro adesivo, scritto a mano; richiami barrati in rosso, minimappa disegnata, tasche come bustine di carta; il resoconto è uno scontrino che si stampa riga per riga con il timbro "RECORD!"; il menu è un quaderno con le partite su schede.
- **B · Carta da gioco:** blu notte e oro, caratteri grossi con contorno; soldi su una moneta, richiami come scudi, tasche come una mano di carte a ventaglio; il resoconto gira sei carte una alla volta e chiude con il totale in oro che rimbalza; il menu ha le tre partite come carte grandi.
- **C · Vetro pulito:** pannelli scuri trasparenti, testo sottile, un solo colore d'accento (il giallo del tablet); tutto piccolo e ai bordi; il resoconto mostra prima il totale enorme che sale, poi l'elenco; menu a due colonne.

**Comparsa:** ogni schermata entra pezzo per pezzo, nel modo dello stile: A i fogli cadono un po' storti e si raddrizzano, B le carte saltano fuori e rimbalzano, C tutto sfuma e scivola piano. R la rifà.

**Eventi da provare:** nell'HUD E ruba una bustina (entra nelle tasche), W prende un richiamo, M aggiunge 350 €; nel tablet B compra il primo potenziamento che ti puoi permettere (soldi che scendono, tacca che si riempie, riga evidenziata), M aggiunge soldi. Ogni stile ha il suo modo: A riscrive il numero con un tremolio e un timbro COMPRATO, B conta veloce con un colpo di grandezza e un lampo d'oro, C fa scorrere il numero e sfuma una striscia gialla.

**Tasti:** ← → stile, 1–4 schermata (HUD, tablet, resoconto, menu), R rifà la comparsa, S rallenta tutto a un quarto (per guardare le animazioni), X rimette i dati di partenza, H nasconde la barra.

Screenshot automatici: `godot --path prototypes/ui_style -- shot` (salva in `screenshots/`).

## Esito

Scelta la **A · Cartoleria** per tutte le schermate: carta, post-it e nastro adesivo, scritto a mano con inchiostro scuro e segni in rosso; comparsa a fogli che cadono un po' storti e si raddrizzano; soldi riscritti con un tremolio e "+350 €" che sale; timbri rossi ("COMPRATO", "RECORD!"). B e C sono rimaste com'erano.
