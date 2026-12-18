extends Node
## Segnali dei fatti avvenuti (furto riuscito, flagrante, cacciata, tasche svuotate,
## vendita, carta nell'album…), ascoltati da Polaroid, Foglietto, sottotitoli, audio e HUD.
## Ogni ticket aggiunge qui i segnali dei fatti che introduce. Nessuno stato.

## Una bustina è passata dallo scaffale del negozio `shop` (indice nel Run) alle tasche.
@warning_ignore("unused_signal")
signal pack_stolen(shop: int, spot: int)
