# PROTOTIPO USA E GETTA: resoconto serale

Ticket: https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/36. Non va unito a `main`.

**Domanda:** il contenuto del resoconto serale è deciso (SPEC §5.5); in che ordine compaiono le righe, quanto dura il contatore, cosa si può saltare, come si mostrano record, Bustina d'oro, set completati e carte in tendenza, e come si passa dal resoconto alla sera?

**Avvio** (Godot 4.8): `godot --path prototypes/evening_report`

Tutte e tre le varianti usano lo stile Cartoleria già deciso (§10) e gli stessi dati finti; cambia il modo in cui il resoconto scorre.

- **A · Scontrino unico:** uno scontrino che si stampa riga per riga (bottino, incassi, totale, notizie, eventi speciali in un riquadro a stelle, tendenze), circa 8 s in una giornata ricca. Spazio stampa tutto subito; di nuovo Spazio strappa lo scontrino e sei nella sera.
- **B · Foglio dopo foglio:** ogni parte è un foglio che cade al centro (bottino, incassi, brutte notizie, Bustina d'oro, set completato, borsa delle carte); Spazio lo manda sulla pila. Il totale cresce su un post-it in alto. Tenere premuto Spazio salta tutti i fogli. I fogli che non servono (niente cacciate, niente Bustina d'oro) non compaiono.
- **C · Prima il totale:** un post-it con il guadagno del giorno che sale (circa 2 s), poi tutto il resto si attacca intorno in un colpo solo e puoi già muoverti. Spazio stacca tutto; resta un foglietto in alto a sinistra da riaprire con F.

**Tasti:** ← → variante, D giornata ricca / normale, Spazio o clic avanza, R rifà, S rallenta a un quarto, H nasconde la barra.

Screenshot automatici: `godot --path prototypes/evening_report -- shot` (salva in `screenshots/`).

## Esito

Scelta la **A · Scontrino unico**: uno scontrino che si stampa riga per riga (bottino, incassi e totale, notizie, eventi speciali in un riquadro a stelle, in tendenza), circa 8 s in una giornata ricca; timbro "RECORD!" con il record di prima; Spazio stampa tutto subito, poi strappa lo scontrino e si passa alla sera. B e C sono rimaste com'erano.
