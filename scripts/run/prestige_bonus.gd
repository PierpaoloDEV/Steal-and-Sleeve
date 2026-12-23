class_name PrestigeBonus
extends Resource
## Un bonus che si compra con la Notorietà (SPEC §9.8): una risorsa in `data/prestige/`. Vale dal
## primo giorno in tutte le città successive. Quasi tutti danno in anticipo un potenziamento (`grants`);
## Valigetta e Fodera doppia danno soldi e tasche (`amounts`); la Statua non dà niente.

## Il nome del file e dei salvataggi: non cambia mai.
@export var id := ""
@export var name_key := ""
@export var effect_key := ""
## Quanta Notorietà costa ogni livello, in ordine.
@export var prices: PackedInt32Array = []
## Senza limite: dopo l'ultimo prezzo ogni livello costa uguale (la Statua).
@export var endless := false
## Il potenziamento (`Upgrades`) che si ha già, e il suo livello per ogni livello del bonus.
@export var grants := ""
@export var grant_levels: PackedInt32Array = []
## Cosa dà ogni livello quando è una quantità: centesimi per la Valigetta, tasche per la Fodera.
@export var amounts: PackedInt64Array = []


## Se dopo `level` livelli non c'è più niente da comprare.
func is_maxed(level: int) -> bool:
	return not endless and level >= prices.size()


## Quanto costa il livello dopo i `level` già comprati; 0 se non ce n'è un altro.
func price(level: int) -> int:
	return 0 if is_maxed(level) else prices[mini(level, prices.size() - 1)]


## Il livello di `grants` che si ha con `level` livelli di questo bonus.
func granted(level: int) -> int:
	return grant_levels[mini(level, grant_levels.size()) - 1] if level > 0 and not grant_levels.is_empty() else 0


## La quantità che si ha con `level` livelli.
func amount(level: int) -> int:
	return amounts[mini(level, amounts.size()) - 1] if level > 0 and not amounts.is_empty() else 0
