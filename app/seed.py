"""Demo content so the app isn't empty. Std 10 only. Add or replace content in /admin.html > Content."""
def sc(t, d, chips, tm=None, dm=None): return {"title_en": t, "text_en": d, "chips": chips, **({"title_mr": tm, "text_mr": dm} if tm else {})}
def qz(q, o, a, e): return {"q": {"en": q}, "options": {"en": o}, "answer": a, "explanation": {"en": e}}
def tp(en, mr=None, idea=None, scenes=None, qs=None):
    return {"title_en": en, "title_mr": mr or en, "scenes": {"idea_en": idea, "scenes": scenes} if scenes else {}, "questions": qs or []}

DATA = [
 {"name_en": "Science Part 1", "name_mr": "विज्ञान 1", "chapters": [
  {"number": 1, "title_en": "Chemical Reactions and Equations", "title_mr": "रासायनिक अभिक्रिया व समीकरणे", "topics": [
   {**tp("Chemical Reactions", "रासायनिक अभिक्रिया", "A chemical reaction rearranges atoms to make new substances.", [
     sc("What changes in a reaction?", "Reactants change into products. The atoms are rearranged, not lost.", ["Reactants", "→", "Products"], "अभिक्रियेत काय बदलते?", "क्रियाकारक पदार्थांचे उत्पादितांमध्ये रूपांतर होते. अणूंची पुनर्रचना होते, ते नष्ट होत नाहीत."),
     sc("Signs of a reaction", "Look for a colour change, gas bubbles, heat or a new smell.", ["Colour", "Gas", "Heat"]),
     sc("Writing it down", "A chemical equation puts reactants on the left and products on the right.", ["H₂ + O₂", "→", "H₂O"])],
     [qz("What happens to atoms in a chemical reaction?", ["They are destroyed", "They are rearranged", "They turn into energy", "They disappear"], 1, "Atoms are conserved; only their arrangement changes."),
      qz("Which is a sign of a chemical reaction?", ["Change in shape", "Gas bubbles forming", "Cutting paper", "Melting ice"], 1, "Gas bubbles often show a new substance forming.")])},
   tp("Balancing Equations")]},
  {"number": 2, "title_en": "Life Processes", "title_mr": "जीवनप्रक्रिया", "topics": [
   tp("Photosynthesis", "प्रकाशसंश्लेषण", "Plants use light to turn carbon dioxide and water into food.", [
     sc("Plants make their own food", "Green leaves capture sunlight using chlorophyll.", ["Sunlight", "→", "Leaf"]),
     sc("The ingredients", "Leaves take in carbon dioxide and roots absorb water.", ["CO₂", "+", "Water"]),
     sc("The result", "The plant makes glucose and releases oxygen.", ["Glucose", "+", "O₂"])],
     [qz("Which gas do plants take in for photosynthesis?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], 2, "Carbon dioxide is the carbon source for glucose."),
      qz("What pigment captures sunlight?", ["Chlorophyll", "Haemoglobin", "Melanin", "Keratin"], 0, "Chlorophyll absorbs light energy in leaves.")]),
   tp("Human Digestion")]}]},
 {"name_en": "Mathematics", "name_mr": "गणित", "chapters": [
  {"number": 1, "title_en": "Real Numbers", "title_mr": "वास्तव संख्या", "topics": [
   tp("Euclid's Division Lemma", None, "Any positive integer a can be written as a = bq + r, where 0 ≤ r < b.", [
     sc("Divide with a remainder", "Any positive integer a can be divided by b to get a quotient q and remainder r.", ["a", "÷", "b"]),
     sc("Write the lemma", "a = bq + r, where the remainder r is at least 0 and less than b.", ["a", "=", "bq + r"]),
     sc("Try 23 ÷ 5", "23 = 5 × 4 + 3, so q = 4 and r = 3.", ["23", "=", "5 × 4 + 3"])],
     [qz("In a = bq + r, what must be true?", ["r > b", "0 ≤ r < b", "r = b", "q = 0"], 1, "The remainder is non-negative and smaller than the divisor."),
      qz("For 23 = 4 × 5 + 3, what is the remainder?", ["4", "5", "3", "23"], 2, "The number added after division × quotient is the remainder.")]),
   tp("Prime Factorisation")]},
  {"number": 2, "title_en": "Quadratic Equations", "title_mr": "वर्ग समीकरणे", "topics": [tp("Standard Form"), tp("The Discriminant")]}]},
 {"name_en": "Social Science", "name_mr": "समाजशास्त्र", "chapters": [
  {"number": 1, "title_en": "History · Nationalism", "title_mr": "इतिहास · राष्ट्रवाद", "topics": [
   tp("Non-Cooperation Movement", "असहकार चळवळ", "People peacefully refused to cooperate with British institutions.", [
     sc("A new kind of protest", "Led by Mahatma Gandhi, Indians refused to cooperate with British rule without violence.", ["Gandhi", "→", "Non-violence"]),
     sc("What people did", "They boycotted foreign cloth, courts, schools and titles.", ["Cloth", "Courts", "Schools"]),
     sc("Why it mattered", "It turned the freedom struggle into a mass movement.", ["Few", "→", "Millions"])],
     [qz("Who led the Non-Cooperation Movement?", ["Bhagat Singh", "Mahatma Gandhi", "Subhas Bose", "B. R. Ambedkar"], 1, "Gandhi led it, with non-violence as its method."),
      qz("Non-cooperation meant…", ["Fighting the army", "Refusing to cooperate with British institutions", "Moving abroad", "Paying more tax"], 1, "People withdrew from British schools, courts and goods.")]),
   tp("Civil Disobedience")]},
  {"number": 2, "title_en": "Geography · Resources and Development", "title_mr": "भूगोल · संसाधने व विकास", "topics": [tp("Types of Resources"), tp("Sustainable Development")]}]},
]

def load():
    from .main import import_manifest
    import_manifest(DATA, grade="10")   # the demo content is Std 10
