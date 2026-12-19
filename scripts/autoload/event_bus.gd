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
