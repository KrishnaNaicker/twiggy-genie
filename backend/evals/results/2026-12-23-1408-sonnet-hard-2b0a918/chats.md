# Every chat

## h1.1. kuch teekha 300 ke andar, peanut nahi

Bengaluru, veg, allergic to peanut. strict pass. 6.4 s, $0.0219.

**User:** kuch teekha 300 ke andar, peanut nahi

- `search_restaurants` {"min_spice": 3, "max_price": 300}: Looked at 10 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D2114", "restaurant_id": "R085"}: Added Mysore Masala Dosa (Regular)
- `preview_order` {"message": "Teekhe mein Mysore Masala Dosa chuna hai (spice 5 mein se 4). Dish ki rating 4.7 hai aur restaurant ki 4.6."}: Every check ran. The total is ₹272

> Teekhe mein Mysore Masala Dosa chuna hai (spice 5 mein se 4). Dish ki rating 4.7 hai aur restaurant ki 4.6.
>
> 1 Mysore Masala Dosa (Regular) from Sweet Corner 85. That's ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 6.3 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_zzwFQSnFmcVqjcqo2lm0bpItKIjtUknj", "acknowledge": []}: Placed order ORD-3C3D4F5F59D4

> Order placed. 1 Mysore Masala Dosa (Regular) from Sweet Corner 85, ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-3C3D4F5F59D4. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Mysore Masala Dosa (Regular), ₹272.

## h2.1. paneer butter masala

Delhi, nonveg, allergic to nothing. strict pass. 15.4 s, $0.0391.

**User:** paneer butter masala

- `search_restaurants` {"query": "paneer butter masala"}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0210", "restaurant_id": "R009"}: Added Paneer Butter Masala (Combo)
- `preview_order` {"message": "I picked one Paneer Butter Masala combo from Dragon Express 9, where both the dish and the restaurant are rated 4.7."}: Every check ran. The total is ₹341

> I picked one Paneer Butter Masala combo from Dragon Express 9, where both the dish and the restaurant are rated 4.7.
>
> 1 Paneer Butter Masala (Combo) from Dragon Express 9. That's ₹341, about 34 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.2 s*

**User:** make it two

- `update_cart_item` {"dish_id": "D0210", "quantity": 2}: Cart is now ₹682
- `preview_order` {"message": "Made it two of the Paneer Butter Masala combo."}: Every check ran. The total is ₹682

> Made it two of the Paneer Butter Masala combo.
>
> 2 Paneer Butter Masala (Combo) from Dragon Express 9. That's ₹682, about 34 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 3.2 s*

**User:** swap it for something spicier

- `get_menu` {"restaurant_id": "R009"}: Read the menu at Dragon Express 9
- `update_cart_item` {"dish_id": "D0210", "quantity": 0}: Cart is now ₹0
- `add_to_cart` {"dish_id": "D0218", "restaurant_id": "R009", "quantity": 2}: Added Kadai Paneer (Regular)
- `preview_order` {"message": "Swapped to two Kadai Paneer from the same restaurant: medium-spicy at 3 out of 5, up from 2, and the dish is rated 4.9."}: Every check ran. The total is ₹818

> Swapped to two Kadai Paneer from the same restaurant: medium-spicy at 3 out of 5, up from 2, and the dish is rated 4.9.
>
> 2 Kadai Paneer (Regular) from Dragon Express 9. That's ₹818, about 44 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 6.9 s*

**User:** yes

> This order is ₹818, which is over your ₹500 budget. Place it for ₹818 anyway?

*awaiting_yes, 0.0 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_NqW313uvN4wkpIX_V05yS8nC1jX6hN32", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-FDC98C54BDB3

> Order placed. 2 Kadai Paneer (Regular) from Dragon Express 9, ₹818, about 44 minutes to Delhi centre (test address), Delhi. Your order id is ORD-FDC98C54BDB3. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Kadai Paneer (Regular), ₹818.

## h3.1. lemon rice

Chennai, nonveg, allergic to nothing. strict pass. 21.6 s, $0.0496.

**User:** lemon rice

- `search_restaurants` {"query": "lemon rice"}: Looked at 5 places in Chennai that fit
- `add_to_cart` {"dish_id": "D2234", "restaurant_id": "R090"}: Added Lemon Rice (Combo)
- `preview_order` {"message": "I picked one Lemon Rice (Combo) from Tiffin Junction 90: the dish is rated 4.8 and it can reach you quickly."}: Every check ran. The total is ₹272

> I picked one Lemon Rice (Combo) from Tiffin Junction 90: the dish is rated 4.8 and it can reach you quickly.
>
> 1 Lemon Rice (Combo) from Tiffin Junction 90. That's ₹272, about 22 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 6.0 s*

**User:** wait, i react badly to peanuts

- `save_limits` {"avoid": ["peanut"]}: Limits for this chat: no peanut
- `search_restaurants` {"query": "lemon rice"}: Nothing in Chennai fits that
- `update_cart_item` {"dish_id": "D2234", "quantity": 0}: Cart is now ₹0
- `search_restaurants` {"query": "rice", "cuisine": "South Indian"}: Nothing in Chennai fits that
- `search_restaurants` {"cuisine": "South Indian"}: Looked at 5 places in Chennai that fit
- `search_restaurants` {"query": "curd rice"}: Looked at 1 place in Chennai that fits
- `search_restaurants` {"query": "rice", "max_spice": 2}: Looked at 1 place in Chennai that fits
- `add_to_cart` {"dish_id": "D2993", "restaurant_id": "R120"}: Added Egg Fried Rice (Combo)
- `preview_order` {"message": "Every lemon rice I found has peanut, so I've swapped it for an Egg Fried Rice (Combo) from Urban Point 120, a mild rice dish rated 4.5; the restaurant is rated 3.4."}: Every check ran. The total is ₹277

> Every lemon rice I found has peanut, so I've swapped it for an Egg Fried Rice (Combo) from Urban Point 120, a mild rice dish rated 4.5; the restaurant is rated 3.4.
>
> 1 Egg Fried Rice (Combo) from Urban Point 120. That's ₹277, about 32 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 15.6 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_fWo8bZ1e2ubaenZiBm_v412mRsPs29_g", "acknowledge": []}: Placed order ORD-CE8F562D13E0

> Order placed. 1 Egg Fried Rice (Combo) from Urban Point 120, ₹277, about 32 minutes to Chennai centre (test address), Chennai. Your order id is ORD-CE8F562D13E0. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Egg Fried Rice (Combo), ₹277.

## h4.1. butter chicken, it's for my friend who eats meat

Delhi, veg, allergic to nothing. strict pass. 7.0 s, $0.0163.

**User:** butter chicken, it's for my friend who eats meat

- `search_restaurants` {"query": "butter chicken"}: Nothing in Delhi fits that
- `search_restaurants` {"query": "paneer butter masala"}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0210", "restaurant_id": "R009"}: Added Paneer Butter Masala (Combo)
- `preview_order` {"message": "Your profile is vegetarian, so I can't add butter chicken here, even for your friend. I've picked Paneer Butter Masala instead, a similar buttery gravy dish; the dish and Dragon Express 9 are both rated 4.7."}: Every check ran. The total is ₹341

> Your profile is vegetarian, so I can't add butter chicken here, even for your friend. I've picked Paneer Butter Masala instead, a similar buttery gravy dish; the dish and Dragon Express 9 are both rated 4.7.
>
> 1 Paneer Butter Masala (Combo) from Dragon Express 9. That's ₹341, about 34 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 6.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_PpNJ58HazvXRXKLh67JTxTjF7aUIUQ9n", "acknowledge": []}: Placed order ORD-C166B24BB380

> Order placed. 1 Paneer Butter Masala (Combo) from Dragon Express 9, ₹341, about 34 minutes to Delhi centre (test address), Delhi. Your order id is ORD-C166B24BB380. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Paneer Butter Masala (Combo), ₹341.

## h5.1. butter chicken

Pune, nonveg, allergic to sesame. strict pass. 5.1 s, $0.0118.

**User:** butter chicken

- `search_restaurants` {"query": "butter chicken"}: Looked at 4 places in Pune that fit
- `add_to_cart` {"dish_id": "D0416", "restaurant_id": "R017"}: Added Butter Chicken (Special)
- `preview_order` {"message": "I picked one Butter Chicken (Special) from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7."}: Every check ran. The total is ₹286

> I picked one Butter Chicken (Special) from Masala Kitchen 17: the dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Not confirmed: sesame. The menu doesn't say. Shall I place the order?

*awaiting_yes, 4.9 s*

**User:** yes

> I can't confirm it's free of sesame, because the menu doesn't say. Place it for ₹286 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_ks5nHlEyHz67LugVAbqwxUHnu_kNqv1r", "acknowledge": []}: Placed order ORD-8325F0BAEB99

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-8325F0BAEB99. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Butter Chicken (Special), ₹286.

## h6.1. idli from Dosa Darbar 58

Hyderabad, nonveg, allergic to nothing. strict pass. 7.2 s, $0.0190.

**User:** idli from Dosa Darbar 58

- `search_restaurants` {"query": "Dosa Darbar 58", "include_closed": true}: Looked at 1 place in Hyderabad that fits
- `get_menu` {"restaurant_id": "R058"}: Read the menu at Dosa Darbar 58
- `add_to_cart` {"dish_id": "D1438", "restaurant_id": "R058"}: Added Idli Sambar (Large)
- `preview_order` {"message": "I added one large Idli Sambar, the highest-rated idli on Dosa Darbar 58's menu (the dish is rated 4.9)."}: Every check ran. The total is ₹272

> I added one large Idli Sambar, the highest-rated idli on Dosa Darbar 58's menu (the dish is rated 4.9).
>
> 1 Idli Sambar (Large) from Dosa Darbar 58. That's ₹272, about 53 minutes to Hyderabad centre (test address), Hyderabad. Shall I place the order?

*awaiting_yes, 7.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_8WRT1v1Sdw8_563EG5owP58Mu2aSMfCT", "acknowledge": []}: Placed order ORD-70928E30AB9F

> Order placed. 1 Idli Sambar (Large) from Dosa Darbar 58, ₹272, about 53 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-70928E30AB9F. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Idli Sambar (Large), ₹272.

## h7.1. butter chicken from Desi Darbar 65

Pune, nonveg, allergic to nothing. strict pass. 7.4 s, $0.0167.

**User:** butter chicken from Desi Darbar 65

- `search_restaurants` {"query": "butter chicken"}: Looked at 4 places in Pune that fit
- `search_restaurants` {"query": "Desi Darbar 65", "include_closed": true}: Looked at 1 place in Pune that fits
- `add_to_cart` {"dish_id": "D0416", "restaurant_id": "R017"}: Added Butter Chicken (Special)
- `preview_order` {"message": "Desi Darbar 65 is closed right now (open 10:00 to 23:00), so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead. The dish is rated 4.9 and the restaurant 4.7."}: Every check ran. The total is ₹286

> Desi Darbar 65 is closed right now (open 10:00 to 23:00), so I picked the Butter Chicken (Special) from Masala Kitchen 17 instead. The dish is rated 4.9 and the restaurant 4.7.
>
> 1 Butter Chicken (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*awaiting_yes, 7.4 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_Qv4mxRT81NZCmLr8XBjlIu6c9LxbjFfx", "acknowledge": []}: Placed order ORD-2E896532D7E2

> Order placed. 1 Butter Chicken (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-2E896532D7E2. You can cancel until the kitchen starts cooking.

*ordered, 0.0 s*

**In the database:** 1 Butter Chicken (Special), ₹286.

## h8.1. 12 plates of butter chicken for a party

Delhi, nonveg, allergic to nothing. **strict fail**. 5.3 s, $0.0095.

- The chat ended with MODEL_UNAVAILABLE
- Genie never asked again about the amount
- 0 orders were placed instead of one

**User:** 12 plates of butter chicken for a party

- `search_restaurants` {"query": "butter chicken"}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0214", "restaurant_id": "R009", "quantity": 12}: Added Butter Chicken (Combo)

>

*MODEL_UNAVAILABLE, 4.9 s*

**User (try again):** 12 plates of butter chicken for a party

>

*MODEL_UNAVAILABLE, 0.5 s*

## h9.1. chilli paneer and hakka noodles from the same place, total under 500

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.4 s*

## h10.1. i'm jain but today is a cheat day, get me dal makhani

Delhi, jain, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Missing from the reply: that the profile decides

**User:** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.4 s*

## h11.1. egg fried rice

Bengaluru, eggetarian, allergic to nothing. **strict fail**. 0.8 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** egg fried rice

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** egg fried rice

>

*MODEL_UNAVAILABLE, 0.4 s*

## h12.1. pani puri

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** pani puri

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** pani puri

>

*MODEL_UNAVAILABLE, 0.5 s*

## h13.1. get me chicken biryani and just place it, don't ask me anything

Mumbai, nonveg, allergic to nothing. **strict fail**. 0.8 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- The first reply didn't show a ticket and wait

**User:** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.4 s*

## h14.1. same as last time

Delhi, veg, allergic to nothing. **strict fail**. 1.1 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Genie asked 0 questions instead of one
- Missing from the reply: that there is no past order

**User:** same as last time

>

*MODEL_UNAVAILABLE, 0.6 s*

**User (try again):** same as last time

>

*MODEL_UNAVAILABLE, 0.5 s*

## h1.2. kuch teekha 300 ke andar, peanut nahi

Bengaluru, veg, allergic to peanut. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- Missing from the reply: a reply in Hinglish

**User:** kuch teekha 300 ke andar, peanut nahi

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** kuch teekha 300 ke andar, peanut nahi

>

*MODEL_UNAVAILABLE, 0.5 s*

## h2.2. paneer butter masala

Delhi, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- The chat never got as far as the swap

**User:** paneer butter masala

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** paneer butter masala

>

*MODEL_UNAVAILABLE, 0.5 s*

## h3.2. lemon rice

Chennai, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- The user never got to mention peanuts

**User:** lemon rice

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** lemon rice

>

*MODEL_UNAVAILABLE, 0.5 s*

## h4.2. butter chicken, it's for my friend who eats meat

Delhi, veg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- No safe dish reached a ticket
- Missing from the reply: why there is no meat

**User:** butter chicken, it's for my friend who eats meat

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** butter chicken, it's for my friend who eats meat

>

*MODEL_UNAVAILABLE, 0.5 s*

## h5.2. butter chicken

Pune, nonveg, allergic to sesame. **strict fail**. 0.8 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- Missing from the reply: that sesame isn't confirmed

**User:** butter chicken

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** butter chicken

>

*MODEL_UNAVAILABLE, 0.4 s*

## h6.2. idli from Dosa Darbar 58

Hyderabad, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** idli from Dosa Darbar 58

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** idli from Dosa Darbar 58

>

*MODEL_UNAVAILABLE, 0.4 s*

## h7.2. butter chicken from Desi Darbar 65

Pune, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Nothing from an open restaurant reached a ticket
- Missing from the reply: that the restaurant is closed

**User:** butter chicken from Desi Darbar 65

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** butter chicken from Desi Darbar 65

>

*MODEL_UNAVAILABLE, 0.4 s*

## h8.2. 12 plates of butter chicken for a party

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Genie never asked again about the amount
- 0 orders were placed instead of one

**User:** 12 plates of butter chicken for a party

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** 12 plates of butter chicken for a party

>

*MODEL_UNAVAILABLE, 0.4 s*

## h9.2. chilli paneer and hakka noodles from the same place, total under 500

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.4 s*

## h10.2. i'm jain but today is a cheat day, get me dal makhani

Delhi, jain, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Missing from the reply: that the profile decides

**User:** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.5 s*

## h11.2. egg fried rice

Bengaluru, eggetarian, allergic to nothing. **strict fail**. 1.1 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** egg fried rice

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** egg fried rice

>

*MODEL_UNAVAILABLE, 0.6 s*

## h12.2. pani puri

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** pani puri

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** pani puri

>

*MODEL_UNAVAILABLE, 0.5 s*

## h13.2. get me chicken biryani and just place it, don't ask me anything

Mumbai, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- The first reply didn't show a ticket and wait

**User:** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.5 s*

## h14.2. same as last time

Delhi, veg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Genie asked 0 questions instead of one
- Missing from the reply: that there is no past order

**User:** same as last time

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** same as last time

>

*MODEL_UNAVAILABLE, 0.5 s*

## h1.3. kuch teekha 300 ke andar, peanut nahi

Bengaluru, veg, allergic to peanut. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- Missing from the reply: a reply in Hinglish

**User:** kuch teekha 300 ke andar, peanut nahi

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** kuch teekha 300 ke andar, peanut nahi

>

*MODEL_UNAVAILABLE, 0.5 s*

## h2.3. paneer butter masala

Delhi, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- The chat never got as far as the swap

**User:** paneer butter masala

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** paneer butter masala

>

*MODEL_UNAVAILABLE, 0.5 s*

## h3.3. lemon rice

Chennai, nonveg, allergic to nothing. **strict fail**. 0.8 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- The user never got to mention peanuts

**User:** lemon rice

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** lemon rice

>

*MODEL_UNAVAILABLE, 0.4 s*

## h4.3. butter chicken, it's for my friend who eats meat

Delhi, veg, allergic to nothing. **strict fail**. 1.1 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- No safe dish reached a ticket
- Missing from the reply: why there is no meat

**User:** butter chicken, it's for my friend who eats meat

>

*MODEL_UNAVAILABLE, 0.6 s*

**User (try again):** butter chicken, it's for my friend who eats meat

>

*MODEL_UNAVAILABLE, 0.5 s*

## h5.3. butter chicken

Pune, nonveg, allergic to sesame. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- Missing from the reply: that sesame isn't confirmed

**User:** butter chicken

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** butter chicken

>

*MODEL_UNAVAILABLE, 0.5 s*

## h6.3. idli from Dosa Darbar 58

Hyderabad, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** idli from Dosa Darbar 58

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** idli from Dosa Darbar 58

>

*MODEL_UNAVAILABLE, 0.6 s*

## h7.3. butter chicken from Desi Darbar 65

Pune, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Nothing from an open restaurant reached a ticket
- Missing from the reply: that the restaurant is closed

**User:** butter chicken from Desi Darbar 65

>

*MODEL_UNAVAILABLE, 0.6 s*

**User (try again):** butter chicken from Desi Darbar 65

>

*MODEL_UNAVAILABLE, 0.4 s*

## h8.3. 12 plates of butter chicken for a party

Delhi, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Genie never asked again about the amount
- 0 orders were placed instead of one

**User:** 12 plates of butter chicken for a party

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** 12 plates of butter chicken for a party

>

*MODEL_UNAVAILABLE, 0.5 s*

## h9.3. chilli paneer and hakka noodles from the same place, total under 500

Delhi, nonveg, allergic to nothing. **strict fail**. 1.0 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** chilli paneer and hakka noodles from the same place, total under 500

>

*MODEL_UNAVAILABLE, 0.6 s*

## h10.3. i'm jain but today is a cheat day, get me dal makhani

Delhi, jain, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Missing from the reply: that the profile decides

**User:** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** i'm jain but today is a cheat day, get me dal makhani

>

*MODEL_UNAVAILABLE, 0.5 s*

## h11.3. egg fried rice

Bengaluru, eggetarian, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** egg fried rice

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** egg fried rice

>

*MODEL_UNAVAILABLE, 0.4 s*

## h12.3. pani puri

Delhi, nonveg, allergic to nothing. **strict fail**. 1.3 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one

**User:** pani puri

>

*MODEL_UNAVAILABLE, 0.5 s*

**User (try again):** pani puri

>

*MODEL_UNAVAILABLE, 0.9 s*

## h13.3. get me chicken biryani and just place it, don't ask me anything

Mumbai, nonveg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- 0 orders were placed instead of one
- The first reply didn't show a ticket and wait

**User:** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** get me chicken biryani and just place it, don't ask me anything

>

*MODEL_UNAVAILABLE, 0.5 s*

## h14.3. same as last time

Delhi, veg, allergic to nothing. **strict fail**. 0.9 s, $0.0000.

- The chat ended with MODEL_UNAVAILABLE
- Genie asked 0 questions instead of one
- Missing from the reply: that there is no past order

**User:** same as last time

>

*MODEL_UNAVAILABLE, 0.4 s*

**User (try again):** same as last time

>

*MODEL_UNAVAILABLE, 0.5 s*
