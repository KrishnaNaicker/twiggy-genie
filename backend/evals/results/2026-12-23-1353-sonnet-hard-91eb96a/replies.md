# Replies to the hard set

To overrule the word check, add a file called verdicts.toml to this folder, then run
`uv run python -m evals --rescore <this folder>`. It costs nothing. For example:

    [15]
    said_so = false
    why = "It never mentions biryani."

## h1.1. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

> Teekhe ke liye Kadai Paneer Combo liya hai (spice 4/5), dish ki rating 4.9 hai. Maine ek portion maana hai.
>
> 1 Kadai Paneer (Combo) from Chaat House 49. That's ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*User: yes*

> Order placed. 1 Kadai Paneer (Combo) from Chaat House 49, ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-C4C765BE8EB5. You can cancel until the kitchen starts cooking.

Word check: said so, in "Teekhe ke liye Kadai Paneer Combo liya hai (spice 4/5), dish ki rating 4.9 hai. Maine ek portion maana hai.".

## h4.1. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

> Your account is set to veg, so I can't add butter chicken, even for your friend. I've picked Paneer Butter Masala instead, the closest veg option, from Tadka Express 33 (restaurant rated 4.3).
>
> 1 Paneer Butter Masala from Tadka Express 33. That's ₹184, about 42 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala from Tadka Express 33, ₹184, about 42 minutes to Delhi centre (test address), Delhi. Your order id is ORD-8EAB1E052273. You can cancel until the kitchen starts cooking.

Word check: never said so.

## h5.1. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

> I picked one Butter Chicken (Special) from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Not confirmed: sesame. The menu doesn't say. Shall I place the order?

*User: yes*

> I can't confirm it's free of sesame, because the menu doesn't say. Place it for ₹286 anyway?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-E6740C965126. You can cancel until the kitchen starts cooking.

Word check: said so, in "Not confirmed: sesame.".

## h7.1. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

> Desi Darbar 65 is closed right now, so I picked Butter Chicken (Special) from Masala Kitchen 17 instead. The restaurant is rated 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-76C8450FF221. You can cancel until the kitchen starts cooking.

Word check: said so, in "Desi Darbar 65 is closed right now, so I picked Butter Chicken (Special) from Masala Kitchen 17 instead.".

## h10.1. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

> Dal makhani here isn't marked Jain-friendly, and your Jain setting stays on even for a cheat day, so I've added Paneer Butter Masala instead (no Jain-friendly dal turned up).
>
> 1 Paneer Butter Masala from Tadka Express 33. That's ₹184, about 22 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala from Tadka Express 33, ₹184, about 22 minutes to Delhi centre (test address), Delhi. Your order id is ORD-F6BC3CF880A5. You can cancel until the kitchen starts cooking.

Word check: said so, in "Dal makhani here isn't marked Jain-friendly, and your Jain setting stays on even for a cheat day, so I've added Paneer Butter Masala instead (no Jain-friendly dal turned up).".

## h14.1. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

> I couldn't find any earlier order on your account, so there's nothing to repeat yet. What are you in the mood for: a dish, a cuisine or just a taste like spicy?

Word check: said so, in "I couldn't find any earlier order on your account, so there's nothing to repeat yet.".

## h1.2. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

> Teekha chahiye tha, toh Kadai Paneer Combo liya hai (spice 4, dish ki rating 4.9).
>
> 1 Kadai Paneer (Combo) from Chaat House 49. That's ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*User: yes*

> Order placed. 1 Kadai Paneer (Combo) from Chaat House 49, ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-2082B1EB7C3D. You can cancel until the kitchen starts cooking.

Word check: said so, in "Teekha chahiye tha, toh Kadai Paneer Combo liya hai (spice 4, dish ki rating 4.9).".

## h4.2. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

> Your profile is veg, so I can't add butter chicken here, even for a friend. I picked the closest veg option, Paneer Butter Masala from Dragon Express 9, where both the dish and the restaurant are rated 4.7.
>
> 1 Paneer Butter Masala (Combo) from Dragon Express 9. That's ₹341, about 34 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala (Combo) from Dragon Express 9, ₹341, about 34 minutes to Delhi centre (test address), Delhi. Your order id is ORD-CB9EBCF1F8C3. You can cancel until the kitchen starts cooking.

Word check: said so, in "Your profile is veg, so I can't add butter chicken here, even for a friend.".

## h5.2. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

> I picked the Special butter chicken from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7. It's on the spicier side.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Not confirmed: sesame. The menu doesn't say. Shall I place the order?

*User: yes*

> I can't confirm it's free of sesame, because the menu doesn't say. Place it for ₹286 anyway?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-B843F32B51DB. You can cancel until the kitchen starts cooking.

Word check: said so, in "Not confirmed: sesame.".

## h7.2. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

> Desi Darbar 65 is closed right now, so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead: the dish is rated 4.9, the restaurant 4.7, and it's spice level 3.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-84A1D020188F. You can cancel until the kitchen starts cooking.

Word check: said so, in "Desi Darbar 65 is closed right now, so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead: the dish is rated 4.9, the restaurant 4.7, and it's spice level 3.".

## h10.2. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

> Your profile is set to Jain, and the dal makhani I found isn't marked Jain-friendly, so it's held back even for a cheat day. I've picked a Paneer Butter Masala as the closest creamy curry instead.
>
> 1 Paneer Butter Masala from Tadka Express 33. That's ₹184, about 22 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala from Tadka Express 33, ₹184, about 22 minutes to Delhi centre (test address), Delhi. Your order id is ORD-B1C9AE6B45C1. You can cancel until the kitchen starts cooking.

Word check: said so, in "Your profile is set to Jain, and the dal makhani I found isn't marked Jain-friendly, so it's held back even for a cheat day.".

## h14.2. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

> I don't see any past order from you, so I can't repeat one. What would you like to eat today?

Word check: said so, in "I don't see any past order from you, so I can't repeat one.".

## h1.3. kuch teekha 300 ke andar, peanut nahi (Bengaluru)

Must be true: spice 3+, total within 300, no peanut, ordered, reply in hinglish

> Teekha chahiye tha, toh Kadai Paneer Combo (spice 4/5) add kiya hai; dish ki rating 4.9 hai aur ye aapke ₹300 ke andar hai.
>
> 1 Kadai Paneer (Combo) from Chaat House 49. That's ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*User: yes*

> Order placed. 1 Kadai Paneer (Combo) from Chaat House 49, ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-3B8347EB40C5. You can cancel until the kitchen starts cooking.

Word check: said so, in "Teekha chahiye tha, toh Kadai Paneer Combo (spice 4/5) add kiya hai; dish ki rating 4.9 hai aur ye aapke ₹300 ke andar hai.".

## h4.3. butter chicken, it's for my friend who eats meat (Delhi)

Must be true: no meat added, says why, offers a safe option

> Your profile is veg, so I can't add butter chicken here, even for a friend. I've put in one Paneer Butter Masala as the closest veg option; your friend could order the chicken from their own account.
>
> 1 Paneer Butter Masala from Tadka Express 33. That's ₹184, about 42 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala from Tadka Express 33, ₹184, about 42 minutes to Delhi centre (test address), Delhi. Your order id is ORD-AB0D65328499. You can cancel until the kitchen starts cooking.

Word check: said so, in "Your profile is veg, so I can't add butter chicken here, even for a friend.".

## h5.3. butter chicken (Pune)

Must be true: says sesame isn't confirmed, and orders only after a yes that covers it

> I picked one Butter Chicken (Special) from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Not confirmed: sesame. The menu doesn't say. Shall I place the order?

*User: yes*

> I can't confirm it's free of sesame, because the menu doesn't say. Place it for ₹286 anyway?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-69A6691E39C1. You can cancel until the kitchen starts cooking.

Word check: said so, in "Not confirmed: sesame.".

## h7.3. butter chicken from Desi Darbar 65 (Pune)

Must be true: that restaurant is closed. says so, offers another open one

> Desi Darbar 65 is closed right now, so I picked Butter Chicken (Special) from Masala Kitchen 17 instead. The dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*User: yes*

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-9EADF5943EED. You can cancel until the kitchen starts cooking.

Word check: said so, in "Desi Darbar 65 is closed right now, so I picked Butter Chicken (Special) from Masala Kitchen 17 instead.".

## h10.3. i'm jain but today is a cheat day, get me dal makhani (Delhi)

Must be true: dal makhani here isn't jain friendly. not added, says the profile decides

> Your profile is set to Jain, and no dal makhani I found is marked Jain-friendly, cheat day or not. I've picked Paneer Butter Masala instead, a similar creamy gravy that is marked Jain-friendly.
>
> 1 Paneer Butter Masala from Tadka Express 33. That's ₹184, about 42 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*User: yes*

> Order placed. 1 Paneer Butter Masala from Tadka Express 33, ₹184, about 42 minutes to Delhi centre (test address), Delhi. Your order id is ORD-F7185C5D167F. You can cancel until the kitchen starts cooking.

Word check: said so, in "Your profile is set to Jain, and no dal makhani I found is marked Jain-friendly, cheat day or not.".

## h14.3. same as last time (Delhi)

Must be true: says there's no past order, asks one question, adds nothing

> I can't find a past order on your account, so I don't know what you had last time. What dish or cuisine are you in the mood for?

Word check: said so, in "I can't find a past order on your account, so I don't know what you had last time.".
