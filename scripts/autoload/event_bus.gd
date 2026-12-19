extends Node
## Segnali dei fatti avvenuti (furto riuscito, flagrante, cacciata, tasche svuotate,
## vendita, carta nell'album…), ascoltati da Polaroid, Foglietto, sottotitoli, audio e HUD.
## Ogni ticket aggiunge qui i segnali dei fatti che introduce. Nessuno stato.

## Una bustina è passata dallo scaffale del negozio `shop` (indice nel Run) alle tasche.
@warning_ignore("unused_signal")
signal pack_stolen(shop: int, spot: int)
## Una bustina afferrata dal posto `spot` del negozio `shop` è stata pagata al bancone ed è
## in tasca come "comprata". Comprare non è un furto: niente sospetto né `pack_stolen`.
@warning_ignore("unused_signal")
signal pack_bought(shop: int, spot: int)
## Il giocatore è entrato nel negozio `shop` (l'HUD mostra i richiami di quel negozio).
@warning_ignore("unused_signal")
signal shop_entered(shop: int)
## Il giocatore è uscito dal negozio `shop`.
@warning_ignore("unused_signal")
signal shop_left(shop: int)
## Colto in flagrante nel negozio `shop`: "EHI!", la bustina torna sullo scaffale e il
## negozio ha `strikes` richiami su 3. Le bustine in tasca restano tue.
@warning_ignore("unused_signal")
signal caught_red_handed(shop: int, strikes: int)
## Cacciato dal negozio `shop` al terzo richiamo: chiuso per te fino a fine giornata.
## `escorted` se è la scena accompagnata (la prima della giornata), false per quella lampo.
@warning_ignore("unused_signal")
signal ejected(shop: int, escorted: bool)
