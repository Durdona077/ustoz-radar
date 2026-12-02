"""Curated demo content: materials + question bank (also used by the offline MOCK LLM)."""

MATERIALS = {
    "Math": {
        "Quadratic equations basics": "A quadratic equation has the form ax^2 + bx + c = 0 where a is not zero. "
            "a is the leading coefficient, b the linear coefficient and c the constant term. Example: x^2 - 5x + 6 = 0.",
        "Discriminant": "The discriminant is D = b^2 - 4ac. If D > 0 there are two real roots, if D = 0 there is one real root, "
            "if D < 0 there are no real roots. Roots are x = (-b +- sqrt(D)) / (2a).",
        "Vieta's theorem": "For ax^2 + bx + c = 0 with roots x1 and x2: the sum of roots x1 + x2 = -b/a and the product x1 * x2 = c/a. "
            "Example: for x^2 - 5x + 6 = 0 the sum is 5 and the product is 6, so the roots are 2 and 3.",
        "Factoring": "Factoring rewrites a quadratic as a product. Difference of squares: x^2 - 9 = (x - 3)(x + 3). "
            "Trinomial: x^2 - 5x + 6 = (x - 2)(x - 3). Set each factor to zero to find the roots.",
    },
    "Physics": {
        "Newton's first law": "An object stays at rest or moves with constant velocity unless a net force acts on it. "
            "This tendency to resist changes in motion is called inertia.",
        "Newton's second law": "The net force on an object equals mass times acceleration: F = ma. "
            "With the same mass, doubling the net force doubles the acceleration. Force is measured in newtons.",
        "Newton's third law": "For every action force there is an equal and opposite reaction force. "
            "The two forces act on different objects, so they do not cancel each other.",
        "Friction": "Friction is a force that acts opposite to the relative motion of two surfaces in contact. "
            "It depends on how rough the surfaces are and how hard they are pressed together.",
    },
    "Biology": {
        "Cell structure": "All living things are made of cells. The nucleus controls the cell and holds its DNA. Mitochondria release energy through respiration. "
            "Ribosomes make proteins. The cell membrane controls what enters and leaves. Plant cells also have a cell wall, chloroplasts and a large vacuole; animal cells do not.",
        "Photosynthesis": "Photosynthesis takes place in chloroplasts. Plants use light energy to turn carbon dioxide and water into glucose and oxygen: "
            "6CO2 + 6H2O -> C6H12O6 + 6O2. Chlorophyll absorbs the light. Plants make their own food; the soil only supplies water and minerals, not food.",
        "Cellular respiration": "Cellular respiration releases energy from glucose in every living cell, including plant cells. It takes place mainly in mitochondria: "
            "glucose + oxygen -> carbon dioxide + water + energy. Respiration is a chemical process inside cells, different from breathing, which moves air in and out of the lungs.",
        "Genetics basics": "Genes are sections of DNA that carry instructions for traits. Each gene has versions called alleles. A dominant allele (T) shows in the organism even when only one copy is present; "
            "a recessive allele (t) shows only when two copies are present (tt). Crossing two heterozygous parents (Tt x Tt) gives about 3 dominant : 1 recessive offspring.",
    },
}

# q = (qtype, text, options|None, answer, points, explanation, keywords|None)
BANK = {
    "Math": {
        "Quadratic equations basics": [
            ("mcq", "Which of these is a quadratic equation?", ["2x + 3 = 0", "x^2 - 5x + 6 = 0", "x^3 - 1 = 0", "1/x = 2"], "x^2 - 5x + 6 = 0", 1, "A quadratic has x^2 as its highest power.", None),
            ("tf", "In ax^2 + bx + c = 0, the coefficient a can be zero.", ["True", "False"], "False", 1, "If a = 0 the equation becomes linear.", None),
            ("fill", "In ax^2 + bx + c = 0, the term c is called the ____ term.", None, "constant", 1, "c does not contain x.", None),
        ],
        "Discriminant": [
            ("mcq", "What is the discriminant formula?", ["b^2 - 4ac", "b^2 + 4ac", "4ac - b^2", "a^2 - 4bc"], "b^2 - 4ac", 1, "D = b^2 - 4ac.", None),
            ("mcq", "If D < 0, the quadratic equation has:", ["two real roots", "one real root", "no real roots", "infinitely many roots"], "no real roots", 1, "A negative D means no real square root.", None),
            ("written", "Explain, using the discriminant, why x^2 + 2x + 5 = 0 has no real roots.", None, "D = 4 - 20 = -16 < 0, so no real roots", 3, "D = b^2 - 4ac = -16 is negative.", ["discriminant", "-16", "negative", "no real"]),
        ],
        "Vieta's theorem": [
            ("mcq", "For x^2 - 5x + 6 = 0, what is the sum of the roots?", ["5", "-5", "6", "-6"], "5", 1, "Sum = -b/a = 5.", None),
            ("mcq", "For x^2 - 5x + 6 = 0, what is the product of the roots?", ["5", "6", "-6", "1"], "6", 1, "Product = c/a = 6.", None),
            ("fill", "For ax^2 + bx + c = 0 the sum of the roots equals ____.", None, "-b/a", 1, "Vieta: x1 + x2 = -b/a.", None),
        ],
        "Factoring": [
            ("mcq", "Factor x^2 - 9.", ["(x - 3)(x + 3)", "(x - 9)(x + 1)", "(x - 3)^2", "(x + 9)(x - 1)"], "(x - 3)(x + 3)", 1, "Difference of squares.", None),
            ("tf", "x^2 - 5x + 6 = (x - 2)(x - 3).", ["True", "False"], "True", 1, "2 + 3 = 5 and 2 * 3 = 6.", None),
            ("fill", "The roots of (x - 2)(x - 3) = 0 are 2 and ____.", None, "3", 1, "Set each factor to zero.", None),
        ],
    },
    "Physics": {
        "Newton's first law": [
            ("mcq", "An object at rest stays at rest unless:", ["a net force acts on it", "it is heavy", "it is cold", "gravity stops"], "a net force acts on it", 1, "First law.", None),
            ("tf", "Inertia is the tendency of an object to resist changes in its motion.", ["True", "False"], "True", 1, "That is the definition of inertia.", None),
            ("fill", "Newton's first law is also called the law of ____.", None, "inertia", 1, "Inertia.", None),
        ],
        "Newton's second law": [
            ("mcq", "Which formula expresses Newton's second law?", ["F = ma", "F = mv", "F = m/a", "F = a/m"], "F = ma", 1, "Force = mass x acceleration.", None),
            ("mcq", "A 2 kg object accelerates at 3 m/s^2. What is the net force?", ["6 N", "5 N", "1.5 N", "9 N"], "6 N", 1, "F = 2 x 3 = 6 N.", None),
            ("written", "What happens to acceleration if the net force doubles and the mass stays the same? Explain.", None, "Acceleration doubles because a = F/m", 3, "a is proportional to F.", ["double", "twice", "proportional", "acceleration"]),
        ],
        "Newton's third law": [
            ("mcq", "Action and reaction forces act on:", ["the same object", "different objects", "no objects", "only moving objects"], "different objects", 1, "They act on two different bodies.", None),
            ("tf", "Action and reaction forces cancel each other out.", ["True", "False"], "False", 1, "They act on different objects.", None),
            ("fill", "For every action there is an equal and opposite ____.", None, "reaction", 1, "Third law.", None),
        ],
        "Friction": [
            ("mcq", "Friction acts:", ["along the direction of motion", "opposite to relative motion", "perpendicular to the surface", "only in liquids"], "opposite to relative motion", 1, "It opposes sliding.", None),
            ("tf", "Friction depends on how rough the surfaces are.", ["True", "False"], "True", 1, "Rougher surfaces, more friction.", None),
            ("fill", "The SI unit of force is the ____.", None, "newton", 1, "N = kg m/s^2.", None),
        ],
    },
    "Biology": {
        "Cell structure": [
            ("mcq", "Which organelle releases energy for the cell?", ["Nucleus", "Mitochondria", "Ribosome", "Cell wall"], "Mitochondria", 1, "Mitochondria release energy by respiration.", None),
            ("tf", "Animal cells have a cell wall.", ["True", "False"], "False", 1, "Only plant cells (and some other organisms) have a cell wall.", None),
            ("fill", "The ____ contains the cell's DNA.", None, "nucleus", 1, "The nucleus holds the DNA.", None),
        ],
        "Photosynthesis": [
            ("mcq", "Where does photosynthesis take place?", ["Chloroplasts", "Mitochondria", "Nucleus", "Vacuole"], "Chloroplasts", 1, "Chloroplasts contain chlorophyll.", None),
            ("mcq", "Which gas do plants release during photosynthesis?", ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], "Oxygen", 1, "6CO2 + 6H2O -> C6H12O6 + 6O2.", None),
            ("tf", "Plants take their food from the soil.", ["True", "False"], "False", 1, "Plants make glucose by photosynthesis; soil gives water and minerals.", None),
            ("written", "Explain where a plant gets the matter it uses to build glucose.", None, "From carbon dioxide in the air and water from the soil, using light energy; not from soil as food", 3,
             "Glucose is built from CO2 and water in photosynthesis.", ["carbon dioxide", "water", "air", "light"]),
        ],
        "Cellular respiration": [
            ("mcq", "Which organisms carry out cellular respiration?", ["Only animals", "Only plants", "Animals and plants", "Only bacteria"], "Animals and plants", 1, "All living cells respire, including plant cells.", None),
            ("tf", "Respiration and breathing mean the same thing.", ["True", "False"], "False", 1, "Breathing moves air; respiration releases energy in cells.", None),
            ("fill", "Glucose and oxygen are used to release ____ in respiration.", None, "energy", 1, "Respiration releases energy from glucose.", None),
        ],
        "Genetics basics": [
            ("mcq", "An organism has alleles Tt, where T is dominant. Which trait shows?", ["The dominant trait", "The recessive trait", "Both equally", "Neither"], "The dominant trait", 1, "A dominant allele shows even with one copy.", None),
            ("mcq", "Crossing Tt x Tt gives roughly what ratio of dominant : recessive offspring?", ["3 : 1", "1 : 1", "1 : 3", "2 : 1"], "3 : 1", 1, "TT, Tt, Tt show dominant; tt shows recessive.", None),
            ("tf", "A dominant allele is always the most common allele in a population.", ["True", "False"], "False", 1, "Dominant describes how an allele shows, not how common it is.", None),
            ("written", "Explain why two brown-eyed parents (Bb x Bb) can have a blue-eyed child (bb).", None, "Both parents carry the recessive allele b, and the child can inherit b from each parent so shows the recessive trait", 3,
             "Each heterozygous parent can pass on b.", ["recessive", "both", "allele", "carry"]),
        ],
    },
}


# Misconception map: question text -> {wrong option -> misconception label}.
# A wrong answer that matches a tagged option is evidence for that misconception (used by teacher analytics).
# Order matters for the demo seed: earlier entries are chosen more often.
MISC = {
    "Which of these is a quadratic equation?": {"x^3 - 1 = 0": "Confuses the degree of an equation"},
    "What is the discriminant formula?": {"b^2 + 4ac": "Sign error in the discriminant (+4ac)", "4ac - b^2": "Sign error in the discriminant (+4ac)", "a^2 - 4bc": "Mixes up coefficients a, b, c"},
    "If D < 0, the quadratic equation has:": {"one real root": "Confuses D < 0 with D = 0", "two real roots": "Thinks every quadratic has real roots"},
    "For x^2 - 5x + 6 = 0, what is the sum of the roots?": {"-5": "Forgets the minus sign in Vieta (sum = -b/a)", "6": "Mixes up sum and product of roots"},
    "For x^2 - 5x + 6 = 0, what is the product of the roots?": {"5": "Mixes up sum and product of roots", "-6": "Forgets the minus sign in Vieta (sum = -b/a)"},
    "Factor x^2 - 9.": {"(x - 3)^2": "Confuses difference of squares with a perfect square", "(x - 9)(x + 1)": "Factors incorrectly"},
    "A 2 kg object accelerates at 3 m/s^2. What is the net force?": {"5 N": "Adds mass and acceleration instead of multiplying", "1.5 N": "Divides instead of multiplying (F = m/a)"},
    "Which formula expresses Newton's second law?": {"F = m/a": "Divides instead of multiplying (F = m/a)", "F = mv": "Confuses force with momentum"},
    "Action and reaction forces act on:": {"the same object": "Thinks action-reaction forces act on the same object"},
    "Action and reaction forces cancel each other out.": {"True": "Thinks action-reaction forces act on the same object"},
    "Friction acts:": {"along the direction of motion": "Thinks friction helps motion"},
    "An object at rest stays at rest unless:": {"it is heavy": "Thinks heavy objects cannot move without force"},
    "Which organelle releases energy for the cell?": {"Nucleus": "Thinks the nucleus produces energy", "Ribosome": "Thinks ribosomes produce energy"},
    "Animal cells have a cell wall.": {"True": "Thinks animal cells have a cell wall"},
    "Where does photosynthesis take place?": {"Mitochondria": "Confuses chloroplasts with mitochondria"},
    "Which gas do plants release during photosynthesis?": {"Carbon dioxide": "Mixes up inputs and outputs of photosynthesis"},
    "Plants take their food from the soil.": {"True": "Thinks plants eat soil"},
    "Which organisms carry out cellular respiration?": {"Only animals": "Thinks plants do not respire"},
    "Respiration and breathing mean the same thing.": {"True": "Confuses respiration with breathing"},
    "An organism has alleles Tt, where T is dominant. Which trait shows?": {"Both equally": "Thinks heterozygous organisms show both traits equally"},
    "Crossing Tt x Tt gives roughly what ratio of dominant : recessive offspring?": {"1 : 1": "Mixes up monohybrid cross ratios"},
    "A dominant allele is always the most common allele in a population.": {"True": "Thinks dominant means most common"},
}

# Which topic a misconception belongs to is derived from the question; this is the short plain-language explanation
# shown to the teacher next to a misconception.
MISC_HINT = {
    "Forgets the minus sign in Vieta (sum = -b/a)": "Students write the sum of roots as b/a. Show x^2 - 5x + 6: sum is +5 because -b/a = 5.",
    "Mixes up sum and product of roots": "Students swap x1+x2 and x1*x2. Drill: sum -> -b/a, product -> c/a.",
    "Sign error in the discriminant (+4ac)": "Students write b^2 + 4ac. Use a negative-D example to show why the minus matters.",
    "Confuses D < 0 with D = 0": "Students link D<0 with one root. Graph a parabola that never touches the x-axis.",
    "Thinks action-reaction forces act on the same object": "Draw a free-body diagram for each object separately.",
    "Confuses chloroplasts with mitochondria": "Both organelles are linked to energy. Contrast: chloroplasts MAKE glucose (photosynthesis); mitochondria RELEASE energy from glucose.",
    "Mixes up inputs and outputs of photosynthesis": "Write 6CO2 + 6H2O -> C6H12O6 + 6O2 and colour inputs and outputs differently.",
    "Thinks plants eat soil": "Retell the willow-tree experiment: the tree gained kilograms, the soil almost nothing - the mass came from air and water.",
    "Thinks plants do not respire": "Plants respire day and night, but photosynthesise only in light. Compare the two equations side by side.",
    "Confuses respiration with breathing": "Breathing = moving air (lungs). Respiration = releasing energy from glucose inside cells.",
    "Thinks dominant means most common": "Use a Punnett square and a rare dominant example (e.g. extra fingers): dominant describes expression, not frequency.",
    "Divides instead of multiplying (F = m/a)": "Use units: N = kg * m/s^2, so mass and acceleration multiply.",
}
