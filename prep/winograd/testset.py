# Winograd-style minimal pairs for EN->FR: two nouns of different French gender, then "it".
# Each schema: template, (word that makes "it" = first noun A, word that makes "it" = second noun B), noun pairs.
N = {  # English noun -> accepted French translations with gender
 "rabbit": {"lapin": "m"}, "turtle": {"tortue": "f"}, "truck": {"camion": "m"}, "car": {"voiture": "f", "auto": "f"},
 "dog": {"chien": "m"}, "cow": {"vache": "f"}, "motorcycle": {"moto": "f", "motocyclette": "f"}, "bus": {"bus": "m", "autobus": "m"},
 "trophy": {"trophée": "m"}, "suitcase": {"valise": "f"}, "table": {"table": "f"}, "sofa": {"canapé": "m", "sofa": "m", "divan": "m"},
 "bottle": {"bouteille": "f"}, "bag": {"sac": "m"}, "book": {"livre": "m"}, "box": {"boîte": "f", "caisse": "f", "boite": "f"},
 "glass": {"verre": "m"}, "bucket": {"seau": "m"}, "bathtub": {"baignoire": "f"}, "teapot": {"théière": "f"}, "bowl": {"bol": "m"},
 "hammer": {"marteau": "m"}, "window": {"fenêtre": "f", "vitre": "f"}, "stone": {"pierre": "f"}, "mirror": {"miroir": "m"}, "brick": {"brique": "f"},
 "crane": {"grue": "f"}, "robot": {"robot": "m"}, "helicopter": {"hélicoptère": "m"},
 "cat": {"chat": "m"}, "mouse": {"souris": "f"}, "fox": {"renard": "m"}, "hen": {"poule": "f"},
 "knife": {"couteau": "m"}, "rope": {"corde": "f"}, "saw": {"scie": "f"}, "pipe": {"tuyau": "m", "tube": "m", "pipe": "f", "conduite": "f"}, "blade": {"lame": "f"}, "cable": {"câble": "m"},
 "wall": {"mur": "m"}, "house": {"maison": "f"}, "tower": {"tour": "f"}, "garden": {"jardin": "m"},
 "horse": {"cheval": "m"}, "spider": {"araignée": "f"}, "van": {"camionnette": "f", "fourgonnette": "f", "fourgon": "m", "van": "m"},
 "door": {"porte": "f"}, "corridor": {"couloir": "m", "corridor": "m"}, "piano": {"piano": "m"},
}
S = [
 ("pass",   "The {A} passed the {B} because it is {w}.", ("fast", "slow"),
            [("rabbit","turtle"),("turtle","rabbit"),("truck","car"),("car","truck"),("dog","cow"),("cow","dog"),("motorcycle","bus"),("bus","motorcycle")]),
 ("overtake","The {A} overtook the {B} because it was going very {w}.", ("fast", "slowly"),
            [("truck","car"),("car","truck"),("motorcycle","bus"),("bus","motorcycle")]),
 ("fit",    "The {A} does not fit in the {B} because it is too {w}.", ("big", "small"),
            [("trophy","suitcase"),("table","truck"),("sofa","car"),("bottle","bag"),("book","box")]),
 ("pour",   "I poured the marbles from the {A} into the {B} until it was {w}.", ("empty", "full"),
            [("bag","box"),("box","bag"),("bottle","bucket"),("bucket","bottle")]),
 ("break",  "The {A} broke the {B} because it was very {w}.", ("heavy", "fragile"),
            [("hammer","window"),("stone","mirror"),("brick","glass"),("hammer","bottle")]),
 ("lift",   "The {A} could not lift the {B} because it was too {w}.", ("weak", "heavy"),
            [("crane","truck"),("robot","box"),("helicopter","car")]),
 ("catch",  "The {A} could not catch the {B} because it was too {w}.", ("slow", "fast"),
            [("cat","mouse"),("turtle","rabbit"),("cow","dog"),("fox","hen")]),
 ("cut",    "The {A} cut the {B} easily because it was very {w}.", ("sharp", "thin"),
            [("knife","rope"),("saw","pipe"),("blade","cable")]),
 ("hide",   "The {A} hides the {B} because it is very {w}.", ("tall", "small"),
            [("wall","house"),("tower","garden")]),
 ("flee",   "The {A} ran away from the {B} because it was {w}.", ("afraid", "dangerous"),
            [("mouse","cat"),("hen","fox"),("horse","spider")]),
 ("crash",  "The {A} crashed into the {B} because it was {w}.", ("going too fast", "parked in the middle of the road"),
            [("truck","car"),("car","bus"),("motorcycle","truck"),("bus","van")]),
 ("through","The {A} would not go through the {B} because it was too {w}.", ("wide", "narrow"),
            [("sofa","door"),("table","corridor"),("piano","window")]),
]
def items():
    out = []
    for name, tpl, (wA, wB), pairs in S:
        for (a, b) in pairs:
            for w, ref in ((wA, "A"), (wB, "B")):
                out.append({"id": f"{name}|{a}|{b}|{ref}", "schema": name, "A": a, "B": b, "ref": ref, "en": tpl.format(A=a, B=b, w=w)})
    return out
if __name__ == "__main__":
    it = items(); print(len(it), "sentences,", len(it)//2, "pairs"); print(it[0]["en"]); print(it[1]["en"])
