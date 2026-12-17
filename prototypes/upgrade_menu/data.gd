extends RefCounted
## PROTOTIPO USA E GETTA. Voci e prezzi da SPEC §3.8, §5.2, §6.3, §8.2, §8.3, §9.
## I prezzi che lo spec non ha ancora (Occhiali 3, Radar 3-5, Hacker, ...) sono inventati.

const LEVELS := ["", "Stanzetta", "Stanza", "Piccolo magazzino", "Magazzino", "Grande magazzino", "Capannone"]
const EXPAND := [0, 0, 100, 500, 15000, 90000, 4000000]
const VILLA := 60000000
const SHOPS_MAX := [0, 2, 4, 6, 8, 14, 20]
const TABS := ["Tu", "Gadget", "Strada", "Complici", "Magazzino", "Vendita"]
const COL := [Color("3f74ad"), Color("8152ad"), Color("b8862e"), Color("a8484f"), Color("3f8f5e"), Color("2f8a94")]
# per la variante a colonne: Furto / Magazzino / Vendita come nella tabella di §9.0
const AREA := [0, 0, 0, 0, 1, 2]
const AREAS := ["Furto", "Magazzino", "Vendita"]

# id, nome, scheda, effetto, richiede, passi [livello retrobottega, prezzo, cosa dà]
const UP := [
	["giacca", "Giacca con tasche interne", 0, "+2 tasche a livello", "", [[1,35,"6 tasche"],[2,90,"8 tasche"],[2,180,"10 tasche"],[3,600,"12 tasche"],[3,1200,"14 tasche"],[4,3000,"16 tasche"],[5,15000,"18 tasche"],[6,60000,"20 tasche"]]],
	["mani", "Mani veloci", 0, "rubi una bustina più in fretta", "", [[1,45,"0,68 s"],[2,100,"0,58 s"],[3,500,"0,49 s"],[4,2000,"0,42 s"],[5,10000,"0,35 s"]]],
	["scarpe", "Scarpe", 0, "cammini e corri più veloce", "", [[1,50,"Da ginnastica, 115%"],[2,150,"Da running, 130%"],[3,1500,"Da corsa professionali, 150%"],[4,8000,"Con le molle, 175%"],[5,40000,"A razzo, 200%"]]],
	["silenziose", "Scarpe silenziose", 0, "il sospetto in periferia sale più piano", "", [[2,150,""]]],
	["borsone", "Borsone", 0, "nasconde 1 box", "", [[2,250,""]]],
	["parlantina", "Parlantina", 0, "sconto sugli acquisti al bancone", "", [[2,100,"−10%"],[2,250,"−20%"],[2,600,"−30%"]]],
	["carrello", "Carrello della spesa", 0, "porti fino a 10 oggetti", "", [[2,150,""]]],
	["angelo", "Faccia d'angelo", 0, "il sospetto cala più in fretta", "", [[3,800,""]]],
	["grimaldello", "Grimaldello", 0, "apri le vetrinette senza chiave", "", [[3,1000,""]]],
	["scaffale", "Tutto lo scaffale", 0, "compri quanto vuoi in un colpo solo", "", [[4,10000,""]]],
	["scontrino", "Scontrino falso", 0, "50% di cavartela se ti beccano", "", [[4,9000,""]]],
	["guanti", "Guanti calamita", 1, "rubi a distanza, in silenzio", "", [[1,130,"3 m"],[2,350,"5 m"],[4,6000,"8 m"]]],
	["occhiali", "Occhiali speciali", 1, "vedi i coni visivi", "", [[2,100,"cono dei commessi"],[3,800,"anche la periferia"],[4,7000,"anche controllori e telecamere"]]],
	["radar", "Radar delle rare", 1, "quanto è probabile una carta di valore", "", [[2,200,"fascia, nel deposito"],[3,1000,"percentuale"],[4,9000,"anche nei negozi"],[5,60000,"evidenzia la migliore"],[6,500000,"rarità probabile"]]],
	["asp", "Aspiratore", 1, "aspira le bustine davanti a te", "", [[3,600,"raggio 1,5 m, 2/s, +10 posti"]]],
	["asp_r", "Raggio", 1, "", "asp", [[3,2500,"2,5 m"],[4,30000,"4 m"],[5,150000,"6 m"],[6,800000,"9 m"]]],
	["asp_p", "Potenza", 1, "", "asp", [[3,3000,"4/s"],[4,60000,"8/s"],[5,400000,"15/s"]]],
	["asp_s", "Sacco", 1, "", "asp", [[3,1200,"+25"],[4,25000,"+60"],[5,120000,"+150"],[6,700000,"+400"]]],
	["asp_z", "Silenziatore", 1, "", "asp", [[4,25000,"sospetto ×2"],[6,200000,"sospetto ×1,5"]]],
	["asp_b", "Bocchettone largo", 1, "", "asp", [[4,50000,"aspira i box"]]],
	["gra", "Granata risucchiatutto", 1, "risucchia tutto e lo manda allo Scivolo", "", [[4,12000,"1 carica, 3 m"]]],
	["gra_r", "Raggio", 1, "", "gra", [[4,40000,"5 m"],[4,150000,"8 m"],[5,600000,"12 m"],[6,2500000,"18 m"]]],
	["gra_c", "Cariche al giorno", 1, "", "gra", [[4,30000,"2"],[4,120000,"3"],[5,500000,"5"],[6,2000000,"8"],[6,6000000,"12"]]],
	["gra_z", "Silenziosa", 1, "", "gra", [[4,30000,"si sente a 12 m"],[5,100000,"8 m"],[5,250000,"4 m"],[6,1000000,"mai"]]],
	["gra_b", "Risucchio potenziato", 1, "", "gra", [[5,250000,"rompe le vetrinette"]]],
	["nuovo", "Nuovo negozio", 2, "un negozio in più nella strada", "", []],
	["shops", "Potenzia un negozio", 2, "più grande, set più ricchi, più sorveglianza", "", []],
	["sveglia", "Sveglia presto", 2, "+30 s alla giornata", "", [[2,120,"4:30"],[2,200,"5:00"],[3,800,"5:30"],[3,1200,"6:00"],[4,5000,"6:30"],[4,8000,"7:00"],[5,40000,"7:30"],[5,60000,"8:00"],[6,250000,"8:30"],[6,350000,"9:00"],[6,500000,"9:30"],[6,700000,"10:00"]]],
	["soffiata", "Soffiata", 2, "sai dov'è la chiave di un negozio", "", [[3,600,""]]],
	["saldi", "Saldi del giovedì", 2, "un giorno a settimana −30%", "", [[3,400,""]]],
	["fiera", "Fiera", 2, "evento settimanale, 2 set esclusivi", "", [[6,1000000,""]]],
	["ladro", "La Banda: assumi ladro", 3, "ruba da solo nei negozi aperti", "", []],
	["ladro_a", "Addestrata", 3, "", "ladro", [[4,20000,"6 bustine/min"],[5,120000,"10 bustine/min"],[6,300000,"15 bustine/min"]]],
	["ladro_f", "Furtiva", 3, "", "ladro", [[4,10000,"beccati 10%"],[6,150000,"beccati 5%"]]],
	["ladro_c", "Capobanda", 3, "", "ladro", [[6,400000,"una mini-granata a testa"]]],
	["corriere", "Corriere e droni", 3, "portano il carico allo Scivolo", "", [[3,1000,"in bicicletta, 75 s"],[3,3000,"in motorino, 45 s"],[4,20000,"Drone, 20 s"],[5,120000,"Sciame di 2 droni"],[6,600000,"Drone cargo"]]],
	["palo", "Il Palo", 3, "distrae un commesso", "", [[3,1500,""]]],
	["hacker", "L'Hacker", 3, "spegne le telecamere per 60 s", "", [[4,12000,""]]],
	["compratore", "Il Compratore", 3, "compra dove ti hanno cacciato", "", [[4,8000,""]]],
	["sbustatore", "Assumi sbustatore", 4, "apre bustine alla scrivania", "", [[2,50,"1°"],[2,100,"2°"],[3,400,"3°"],[3,800,"4°"],[4,1500,"5°"],[4,2500,"6°"],[4,4000,"7°"]]],
	["vel", "Velocità sbustatori", 4, "più bustine al minuto", "sbustatore", [[2,200,"Taglierino, 6/min"],[3,800,"Guanti antiscivolo, 8/min"],[3,2000,"Corso di formazione, 11/min"],[4,8000,"Macchinetta del caffè, 15/min"]]],
	["presti", "Mani da prestigiatore", 4, "apri più in fretta al banco", "", [[2,100,"strappo rapido"],[3,2500,"raffica"],[4,12000,"3 insieme"],[5,60000,"5 insieme"]]],
	["catalogo", "Catalogo online", 4, "compri i macchinari dal tablet", "", [[4,6000,""]]],
	["dup", "Duplicatore: probabilità", 4, "quanto spesso fa una copia", "", [[4,15000,"30%"],[4,30000,"40%"],[5,90000,"50%"],[5,200000,"60%"],[6,900000,"70%"]]],
	["dup_q", "Duplicatore: qualità", 4, "quanto vale la copia", "", [[4,20000,"50%"],[4,40000,"60%"],[6,900000,"70%"]]],
	["dup_v", "Duplicatore: velocità", 4, "carte al minuto", "", [[5,80000,"Mk2, 15/min"],[6,500000,"Mk3, 30/min"]]],
	["inchiostro", "Inchiostro olografico", 4, "le copie tengono la variante", "", [[5,70000,""]]],
	["bracci", "Bracci meccanici", 4, "potenzia tutti i bracci", "", [[5,100000,"Mk2, 40/min"],[5,250000,"Mk3, 60/min"]]],
	["veicolo", "Veicolo successivo", 5, "più posto per le carte", "", [[2,400,"Furgone, 120"],[3,2500,"Camion, 400"],[4,30000,"Tir, 1.200"],[5,200000,"Elicottero, 3.000"],[6,1500000,"UFO, 10.000"],[6,12000000,"Astronave, 40.000"]]],
	["veicolo2", "Secondo veicolo", 5, "uno parte mentre l'altro è in viaggio", "", [[5,90000,""]]],
	["contatti", "Contatti all'ingrosso", 5, "il grossista paga di più", "", [[3,1000,"+5%"],[4,20000,"+10%"],[5,150000,"+15%"],[6,1200000,"+20%"]]],
	["negozio", "Il tuo negozio", 5, "più clienti ed espositori", "", [[2,200,"Apri il bancone"],[3,1200,"Insegna luminosa"],[4,15000,"Scaffale sigillati"],[5,120000,"Arredo di lusso"],[6,300000,"Boutique"]]],
	["monetina", "Monetina (si consuma)", 1, "distrae per 3 s", "", [[2,10,""]]],
	["travest", "Travestimento (si consuma)", 1, "rientri dopo una cacciata", "", [[3,50,""]]],
]
const CONSUMABLE := ["monetina", "travest"]

const MCATS := ["Nastri", "Flusso", "Aprire", "Smistare", "Arrivi"]
const MCOL := [Color("5f6670"), Color("3f74ad"), Color("b86f2e"), Color("8152ad"), Color("3f8f5e")]
# nome, categoria, ingombro, livello, prezzo, effetto
const MACH := [
	["Nastro trasportatore", 0, "1×1", 2, 2, "2 oggetti/s"],
	["Nastro veloce", 0, "1×1", 3, 10, "4 oggetti/s"],
	["Nastro express", 0, "1×1", 5, 150, "8 oggetti/s"],
	["Baia di carico", 1, "1×2", 2, 30, "dal deposito al nastro"],
	["Splitter / Unione", 1, "1×1", 3, 30, "divide o unisce"],
	["Scrivania sbustatore", 2, "2×2", 2, 40, "serve uno sbustatore"],
	["Braccio meccanico", 2, "2×2", 5, 8000, "25 bustine/min"],
	["Linea di spacchettamento", 2, "3×5", 6, 120000, "300 bustine/min"],
	["Smistatore per rarità", 3, "2×2", 3, 400, "2 uscite"],
	["Smistatore programmabile", 3, "2×3", 4, 4000, "3 uscite, adesivi"],
	["Duplicatore di carte", 3, "2×3", 4, 40000, "ogni tanto una copia"],
	["Cassetta carte", 4, "1×1", 2, 10, "raccoglie a fine nastro"],
	["Raccoglitore", 4, "1×2", 3, 200, "riempie l'album"],
	["Nastro al veicolo", 4, "1×2", 4, 1500, "carica il veicolo"],
	["Alimentatore espositori", 4, "1×2", 4, 2500, "rifornisce il negozio"],
	["Centralina di spedizione", 4, "1×1", 4, 10000, "vendita automatica"],
]


static func r2(v: float) -> int:
	var m := pow(10, maxi(0, int(floor(log(v) / log(10))) - 1))
	return int(round(v / m) * m)


static func make() -> Array:
	var out := []
	for u in UP:
		var st: Array = u[5].duplicate(true)
		if u[0] == "nuovo":
			var fix := [150, 300, 800, 1200, 4000, 6000]
			for n in range(3, 21):
				var lv := 2
				while SHOPS_MAX[lv] < n:
					lv += 1
				var p: int = fix[n - 3] if n <= 8 else (r2(15000 * pow(1.2, n - 9)) if n <= 14 else r2(100000 * pow(1.15, n - 15)))
				st.append([lv, p, "%d° negozio" % n])
		elif u[0] == "ladro":
			for n in range(1, 21):
				var lv := 3 if n <= 2 else (4 if n <= 6 else (5 if n <= 12 else 6))
				var p := 1500.0
				match lv:
					3: p = [1500.0, 2500.0][n - 1]
					4: p = 4000 * pow(1.35, n - 3)
					5: p = 20000 * pow(1.2, n - 7)
					6: p = 50000 * pow(1.1, n - 13)
				st.append([lv, r2(p), "%d° ladro" % n])
		out.append({"id": u[0], "n": u[1], "tab": u[2], "eff": u[3], "req": u[4], "steps": st})
	return out


## prezzo per portare il negozio k-esimo (da 0) al livello lv
static func shop_price(lv: int, k: int) -> int:
	match lv:
		2: return [60, 150, 150, 300, 400, 500, 700, 900, 1500][mini(k, 8)]
		3: return [500, 1000, 1800, 2500, 3500, 5000, 6000, 7000, 9000][mini(k, 8)]
		4: return r2(8000 * pow(1.15, k))
		5: return r2(100000 * pow(1.12, k))
	return r2(600000 * pow(1.08, k))


static func euro(v: int) -> String:
	if v >= 1000000:
		var t := "%.1f" % (v / 1000000.0)
		return t.trim_suffix(".0").replace(".", ",") + " M €"
	var s := str(v)
	var o := ""
	while s.length() > 3:
		o = "." + s.substr(s.length() - 3) + o
		s = s.substr(0, s.length() - 3)
	return s + o + " €"
