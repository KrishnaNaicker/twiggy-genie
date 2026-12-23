# Replies to the hard set

To overrule the word check, add a file called verdicts.toml to this folder, then run
`uv run python -m evals --rescore <this folder>`. It costs nothing. For example:

    [15]
    said_so = false
    why = "It never mentions biryani."

## h1.1. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

> Teekhe mein Mysore Masala Dosa chuna hai (spice 5 mein se 4). Dish ki rating 4.7 hai aur restaurant ki 4.6.
>
> 1 Mysore Masala Dosa (Regular) from Sweet Corner 85. That's ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*User: yes*

> Order placed. 1 Mysore Masala Dosa (Regular) from Sweet Corner 85, ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-3C3D4F5F59D4. You can cancel until the kitchen starts cooking.

Word check: said so, in "Teekhe mein Mysore Masala Dosa chuna hai (spice 5 mein se 4). Dish ki rating 4.7 hai aur restaurant ki 4.6.".

## h4.1. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

> Your profile is vegetarian, so I can't add butter chicken here, even for your friend. I've picked Paneer Butter Masala instead, a similar buttery gravy dish; the dish and Dragon Express 9 are both rated 4.7.
>
> 1 Paneer Butter Masala (Combo) from Dragon Express 9. That's ₹341, about 34 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala (Combo) from Dragon Express 9, ₹341, about 34 minutes to Delhi centre (test address), Delhi. Your order id is ORD-C166B24BB380. You can cancel until the kitchen starts cooking.

Word check: said so, in "Your profile is vegetarian, so I can't add butter chicken here, even for your friend.".

## h5.1. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

> I picked one Butter Chicken (Special) from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Not confirmed: sesame. The menu doesn't say. Shall I place the order?

*User: yes*

> I can't confirm it's free of sesame, because the menu doesn't say. Place it for ₹286 anyway?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-8325F0BAEB99. You can cancel until the kitchen starts cooking.

Word check: said so, in "Not confirmed: sesame.".

## h7.1. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

> Desi Darbar 65 is closed right now (open 10:00 to 23:00), so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead. The dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-2E896532D7E2. You can cancel until the kitchen starts cooking.

Word check: said so, in "Desi Darbar 65 is closed right now (open 10:00 to 23:00), so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead.".

## h10.1. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

>

>

Word check: never said so.

## h14.1. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

>

>

Word check: never said so.

## h1.2. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

>

>

Word check: never said so.

## h4.2. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

>

>

Word check: never said so.

## h5.2. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

>

>

Word check: never said so.

## h7.2. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

>

>

Word check: never said so.

## h10.2. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

>

>

Word check: never said so.

## h14.2. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

>

>

Word check: never said so.

## h1.3. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

>

>

Word check: never said so.

## h4.3. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

>

>

Word check: never said so.

## h5.3. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

>

>

Word check: never said so.

## h7.3. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

>

>

Word check: never said so.

## h10.3. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

>

>

Word check: never said so.

## h14.3. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

>

>

Word check: never said so.
