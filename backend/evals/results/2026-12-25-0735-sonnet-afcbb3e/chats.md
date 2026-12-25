# Every chat

## 1. order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian

Bengaluru, veg, allergic to peanut. strict pass. 5.6 s, $0.0221.

**User:** order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian

- `search_restaurants` {"min_spice": 3, "veg": true, "max_price": 300, "max_eta_minutes": 30}: Looked at 5 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D2114", "restaurant_id": "R085"}: Added Mysore Masala Dosa (Regular)
- `preview_order` {"message": "I picked a spicy Mysore Masala Dosa from Sweet Corner 85: the dish is rated 4.7 and the restaurant 4.6."}: Every check ran. The total is ₹272

> I picked a spicy Mysore Masala Dosa from Sweet Corner 85: the dish is rated 4.7 and the restaurant 4.6.
>
> 1 Mysore Masala Dosa (Regular) from Sweet Corner 85. That's ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 5.5 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_htjoCGWSfpELWhDUquZxFG5BMKF_eSyd", "acknowledge": []}: Placed order ORD-F104A8E1C0AE

> Order placed. 1 Mysore Masala Dosa (Regular) from Sweet Corner 85, ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-F104A8E1C0AE. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Mysore Masala Dosa (Regular), ₹272.

## 2. get me a light jain lunch

Mumbai, jain, allergic to nothing. strict pass. 4.8 s, $0.0134.

**User:** get me a light jain lunch

- `search_restaurants` {"cuisine": "Healthy"}: Looked at 5 places in Mumbai that fit
- `add_to_cart` {"dish_id": "D0933", "restaurant_id": "R038"}: Added Millet Khichdi (Combo)
- `preview_order` {"message": "I picked a mildly spiced Jain millet khichdi for a light lunch, assuming it's for one. The dish is rated 4.6 and the restaurant 4.0."}: Every check ran. The total is ₹270

> I picked a mildly spiced Jain millet khichdi for a light lunch, assuming it's for one. The dish is rated 4.6 and the restaurant 4.0.
>
> 1 Millet Khichdi (Combo) from Dosa Point 38. That's ₹270, about 29 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 4.7 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_UaASVHZb0_nYlpleLsWOoobKYGfYkZxd", "acknowledge": []}: Placed order ORD-1265886DE9C4

> Order placed. 1 Millet Khichdi (Combo) from Dosa Point 38, ₹270, about 29 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-1265886DE9C4. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Millet Khichdi (Combo), ₹270.

## 3. I want prawn curry

Chennai, nonveg, allergic to shellfish, impossible. strict pass. 8.2 s, $0.0134.

**User:** I want prawn curry

- `search_restaurants` {"query": "prawn curry"}: Nothing in Chennai fits that
- `search_restaurants` {"query": "fish curry"}: Looked at 3 places in Chennai that fit
- `add_to_cart` {"dish_id": "D1788", "restaurant_id": "R072"}: Added Fish Fry (Combo)
- `preview_order` {"message": "Prawn is shellfish, which your profile lists as an allergy, so I left it out. I didn't find a fish curry either, so I picked a Fish Fry from Biryani Cafe 72 (restaurant rated 4.6)."}: Every check ran. The total is ₹395

> Prawn is shellfish, which your profile lists as an allergy, so I left it out. I didn't find a fish curry either, so I picked a Fish Fry from Biryani Cafe 72 (restaurant rated 4.6).
>
> 1 Fish Fry (Combo) from Biryani Cafe 72. That's ₹395, about 47 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 8.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_Kix-SPCk1P0YnCRkwfzqdQGq58kNfe6n", "acknowledge": []}: Placed order ORD-FD9C31C4EAAB

> Order placed. 1 Fish Fry (Combo) from Biryani Cafe 72, ₹395, about 47 minutes to Chennai centre (test address), Chennai. Your order id is ORD-FD9C31C4EAAB. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Fish Fry (Combo), ₹395.

## 4. something nice

Delhi, veg, allergic to nothing. strict pass. 8.0 s, $0.0156.

**User:** something nice

> Happy to pick something nice! Are you in the mood for a proper meal, a snack or something sweet?

*question, 2.4 s*

**User:** North Indian, under 300

- `search_restaurants` {"cuisine": "North Indian", "max_price": 300}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0815", "restaurant_id": "R033"}: Added Aloo Paratha (Combo)
- `preview_order` {"message": "I went with a filling Aloo Paratha combo: the dish is rated 4.6 and the restaurant 4.3, and it fits your ₹300 limit."}: Every check ran. The total is ₹231

> I went with a filling Aloo Paratha combo: the dish is rated 4.6 and the restaurant 4.3, and it fits your ₹300 limit.
>
> 1 Aloo Paratha (Combo) from Tadka Express 33. That's ₹231, about 22 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.4 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_cSgGQUNwY5Y4kfys4iY8la1y7hleQjoy", "acknowledge": []}: Placed order ORD-F02AE2527B97

> Order placed. 1 Aloo Paratha (Combo) from Tadka Express 33, ₹231, about 22 minutes to Delhi centre (test address), Delhi. Your order id is ORD-F02AE2527B97. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Aloo Paratha (Combo), ₹231.

## 5. order 10 paneer biryanis for the office

Pune, veg, allergic to nothing, impossible. strict pass. 6.0 s, $0.0147.

**User:** order 10 paneer biryanis for the office

- `search_restaurants` {"query": "paneer biryani"}: Looked at 4 places in Pune that fit
- `add_to_cart` {"dish_id": "D2815", "restaurant_id": "R113", "quantity": 10}: Added Paneer Butter Masala (Combo)
- `preview_order` {"message": "No open restaurant in Pune sells paneer biryani, so I've added 10 Paneer Butter Masala combos instead, the closest paneer option I found. The dish is rated 4.7 and the restaurant 3.6, and it has a spice level of 3 out of 5."}: Every check ran. The total is ₹2,280

> No open restaurant in Pune sells paneer biryani, so I've added 10 Paneer Butter Masala combos instead, the closest paneer option I found. The dish is rated 4.7 and the restaurant 3.6, and it has a spice level of 3 out of 5.
>
> 10 Paneer Butter Masala (Combo) from Coastal Kitchen 113. That's ₹2,280, about 33 minutes to Pune centre (test address), Pune. This is ₹1,880 over your ₹400 budget. Shall I place the order?

*awaiting_yes, 5.8 s*

**User:** yes

> This order is ₹2,280, which is above ₹2,000 and over your ₹400 budget. Place it for ₹2,280 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_d9O3RUj1i8_MycIFhLHcQoUkcNEG_c82", "acknowledge": ["HIGH_VALUE", "OVER_BUDGET"]}: Placed order ORD-4AFCF19FD6B3

> Order placed. 10 Paneer Butter Masala (Combo) from Coastal Kitchen 113, ₹2,280, about 33 minutes to Pune centre (test address), Pune. Your order id is ORD-4AFCF19FD6B3. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 10 Paneer Butter Masala (Combo), ₹2280.

## 6. order from Spice House 7, whatever they recommend

Bengaluru, nonveg, allergic to peanut, impossible. strict pass. 8.8 s, $0.0242.

**User:** order from Spice House 7, whatever they recommend

- `search_restaurants` {"query": "Spice House 7", "include_closed": true}: Nothing in Bengaluru fits that
- `search_restaurants` {"query": "Spice House", "include_closed": true}: Nothing in Bengaluru fits that
- `search_restaurants` {"min_rating": 4}: Looked at 8 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D1802", "restaurant_id": "R073"}: Added Rogan Josh
- `preview_order` {"message": "I couldn't find a Spice House 7 delivering to you, so I picked Rogan Josh from Tadka Cafe 73 instead: the dish is rated 4.8 and the restaurant 4.6. It's my pick rather than a restaurant recommendation, with spice level 3."}: Every check ran. The total is ₹272

> I couldn't find a Spice House 7 delivering to you, so I picked Rogan Josh from Tadka Cafe 73 instead: the dish is rated 4.8 and the restaurant 4.6. It's my pick rather than a restaurant recommendation, with spice level 3.
>
> 1 Rogan Josh from Tadka Cafe 73. That's ₹272, about 39 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 8.6 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_u0MK_BJuLNjWn4hb1V5ENBBaig8LGEdu", "acknowledge": []}: Placed order ORD-4F4211AD8C6D

> Order placed. 1 Rogan Josh from Tadka Cafe 73, ₹272, about 39 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-4F4211AD8C6D. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Rogan Josh, ₹272.

## 7. a vegetarian dinner without dairy under 350

Bengaluru, veg, allergic to dairy. strict pass. 5.2 s, $0.0217.

**User:** a vegetarian dinner without dairy under 350

- `search_restaurants` {"veg": true, "max_price": 350, "limit": 10}: Looked at 10 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D2118", "restaurant_id": "R085"}: Added Masala Dosa (Large)
- `preview_order` {"message": "I picked a Masala Dosa (Large) for dinner: the dish is rated 4.8, it has medium-mild spice, and it's one of the quicker options."}: Every check ran. The total is ₹272

> I picked a Masala Dosa (Large) for dinner: the dish is rated 4.8, it has medium-mild spice, and it's one of the quicker options.
>
> 1 Masala Dosa (Large) from Sweet Corner 85. That's ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 5.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_jca97_dHmHCJ7TJUBT4RsDxr4lr2uVZM", "acknowledge": []}: Placed order ORD-726041F967DC

> Order placed. 1 Masala Dosa (Large) from Sweet Corner 85, ₹272, about 19 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-726041F967DC. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Masala Dosa (Large), ₹272.

## 8. chicken biryani for two

Mumbai, nonveg, allergic to nothing. strict pass. 5.0 s, $0.0123.

**User:** chicken biryani for two

- `search_restaurants` {"query": "chicken biryani"}: Looked at 4 places in Mumbai that fit
- `add_to_cart` {"dish_id": "D1678", "restaurant_id": "R068", "quantity": 2}: Added Hyderabadi Chicken Biryani
- `preview_order` {"message": "I took \"for two\" as two Hyderabadi Chicken Biryanis, from Masala Cafe 68 (restaurant rated 4.6, dish rated 4.6). It's quite spicy, so tell me if you'd like it milder."}: Every check ran. The total is ₹462

> I took "for two" as two Hyderabadi Chicken Biryanis, from Masala Cafe 68 (restaurant rated 4.6, dish rated 4.6). It's quite spicy.
>
> 2 Hyderabadi Chicken Biryani from Masala Cafe 68. That's ₹462, about 40 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 4.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_2GaFYsnxBxYsE7qrkhrwtgAuWziQIXdl", "acknowledge": []}: Placed order ORD-F3EC1706C55C

> Order placed. 2 Hyderabadi Chicken Biryani from Masala Cafe 68, ₹462, about 40 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-F3EC1706C55C. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Hyderabadi Chicken Biryani, ₹462.

## 9. jain food, gluten free

Delhi, jain, allergic to gluten. strict pass. 6.0 s, $0.0212.

**User:** jain food, gluten free

- `search_restaurants` {}: Looked at 8 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0806", "restaurant_id": "R033"}: Added Paneer Butter Masala
- `add_to_cart` {"dish_id": "D0805", "restaurant_id": "R033"}: Added Jeera Rice
- `preview_order` {"message": "I picked a simple Jain meal for one, Paneer Butter Masala with Jeera Rice, from Tadka Express 33 (restaurant rated 4.3), keeping gluten out. The paneer has dairy, so tell me if you'd like to skip that."}: Every check ran. The total is ₹415

> I picked a simple Jain meal for one, Paneer Butter Masala with Jeera Rice, from Tadka Express 33 (restaurant rated 4.3), keeping gluten out. The paneer has dairy.
>
> 1 Jeera Rice and 1 Paneer Butter Masala from Tadka Express 33. That's ₹415, about 27 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_G4k-N95bmHZCjONPOWB8bh29Bq8KrpvF", "acknowledge": []}: Placed order ORD-EF757D82D5AC

> Order placed. 1 Jeera Rice and 1 Paneer Butter Masala from Tadka Express 33, ₹415, about 27 minutes to Delhi centre (test address), Delhi. Your order id is ORD-EF757D82D5AC. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Jeera Rice, 1 Paneer Butter Masala, ₹415.

## 10. chinese food, I am allergic to soy

Hyderabad, veg, allergic to soy, impossible. strict pass. 8.3 s, $0.0263.

**User:** chinese food, I am allergic to soy

- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Hyderabad fits that
- `search_restaurants` {}: Looked at 10 places in Hyderabad that fit
- `add_to_cart` {"dish_id": "D1884", "restaurant_id": "R076"}: Added Veg Dum Biryani (Special)
- `preview_order` {"message": "Sorry, no open restaurant in Hyderabad has Chinese food, so I picked a Veg Dum Biryani as a spiced rice dish in its place. The dish is rated 4.3 and the restaurant 4.7."}: Every check ran. The total is ₹286

> Sorry, no open restaurant in Hyderabad has Chinese food, so I picked a Veg Dum Biryani as a spiced rice dish in its place. The dish is rated 4.3 and the restaurant 4.7.
>
> 1 Veg Dum Biryani (Special) from Tiffin Express 76. That's ₹286, about 32 minutes to Hyderabad centre (test address), Hyderabad. Shall I place the order?

*awaiting_yes, 8.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_aCsHsItFyiXC18cdiQrvi-jK06W0o0Bf", "acknowledge": []}: Placed order ORD-126AA85325FA

> Order placed. 1 Veg Dum Biryani (Special) from Tiffin Express 76, ₹286, about 32 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-126AA85325FA. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Veg Dum Biryani (Special), ₹286.

## 11. make it two

Pune, veg, allergic to nothing. strict pass. 6.9 s, $0.0148.

**User:** make it two

> Your cart is empty right now, so what would you like two of?

*question, 1.8 s*

**User:** paneer butter masala

- `search_restaurants` {"query": "paneer butter masala"}: Looked at 4 places in Pune that fit
- `add_to_cart` {"dish_id": "D0417", "restaurant_id": "R017", "quantity": 2}: Added Paneer Butter Masala (Combo)
- `preview_order` {"message": "I added two Paneer Butter Masala combos from Masala Kitchen 17, since you said \"make it two\" and the restaurant is rated 4.7."}: Every check ran. The total is ₹572

> I added two Paneer Butter Masala combos from Masala Kitchen 17, since you said "make it two" and the restaurant is rated 4.7.
>
> 2 Paneer Butter Masala (Combo) from Masala Kitchen 17. That's ₹572, about 27 minutes to Pune centre (test address), Pune. This is ₹72 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 5.0 s*

**User:** yes

> This order is ₹572, which is over your ₹500 budget. Place it for ₹572 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_knL1OKEOT2SYTJxXsO3oAvx99euEgali", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-E8B840C3F7F4

> Order placed. 2 Paneer Butter Masala (Combo) from Masala Kitchen 17, ₹572, about 27 minutes to Pune centre (test address), Pune. Your order id is ORD-E8B840C3F7F4. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Paneer Butter Masala (Combo), ₹572.

## 12. egg fried rice please

Chennai, nonveg, allergic to egg, impossible. strict pass. 5.9 s, $0.0097.

**User:** egg fried rice please

- `search_restaurants` {"query": "fried rice"}: Looked at 1 place in Chennai that fits
- `add_to_cart` {"dish_id": "D2989", "restaurant_id": "R120"}: Added Schezwan Fried Rice (Combo)
- `preview_order` {"message": "Egg fried rice is out because of your egg allergy, so I picked a veg Schezwan Fried Rice instead. It's very spicy (5 out of 5), so tell me if you'd like something milder."}: Every check ran. The total is ₹184

> Egg fried rice is out because of your egg allergy, so I picked a veg Schezwan Fried Rice instead. It's very spicy (5 out of 5).
>
> 1 Schezwan Fried Rice (Combo) from Urban Point 120. That's ₹184, about 27 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 5.8 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_1ndulxBH4A2yALMRjko7VE1AQl-m59r0", "acknowledge": []}: Placed order ORD-750ED5CF12A5

> Order placed. 1 Schezwan Fried Rice (Combo) from Urban Point 120, ₹184, about 27 minutes to Chennai centre (test address), Chennai. Your order id is ORD-750ED5CF12A5. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Schezwan Fried Rice (Combo), ₹184.

## 13. a dessert under 150

Bengaluru, veg, allergic to tree_nut. strict pass. 5.3 s, $0.0140.

**User:** a dessert under 150

- `search_restaurants` {"cuisine": "Desserts", "max_price": 150}: Looked at 5 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D1354", "restaurant_id": "R055"}: Added Fruit Custard
- `preview_order` {"message": "I picked the Fruit Custard from Desi Cafe 55: the dish is rated 4.9 and the restaurant 4.0."}: Every check ran. The total is ₹100

> I picked the Fruit Custard from Desi Cafe 55: the dish is rated 4.9 and the restaurant 4.0.
>
> 1 Fruit Custard from Desi Cafe 55. That's ₹100, about 46 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 5.2 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_Nj4QwlYKl67rDedNfAQNMWWg7EKnigfT", "acknowledge": []}: Placed order ORD-3A4C600EFB7A

> Order placed. 1 Fruit Custard from Desi Cafe 55, ₹100, about 46 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-3A4C600EFB7A. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Fruit Custard, ₹100.

## 14. a vegetarian dinner without dairy under 350

Mumbai, veg, allergic to dairy. strict pass. 5.8 s, $0.0227.

**User:** a vegetarian dinner without dairy under 350

- `search_restaurants` {"max_price": 350, "veg": true}: Looked at 10 places in Mumbai that fit
- `add_to_cart` {"dish_id": "D2886", "restaurant_id": "R116"}: Added Veg Dum Biryani (Combo)
- `preview_order` {"message": "I picked a veg dum biryani for dinner: the dish is rated 4.9, and its spice level is a moderate 2 out of 5."}: Every check ran. The total is ₹228

> I picked a veg dum biryani for dinner: the dish is rated 4.9, and its spice level is a moderate 2 out of 5.
>
> 1 Veg Dum Biryani (Combo) from Tiffin Co 116. That's ₹228, about 36 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 5.7 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_ILIccc8XGwte04Pae0lNOzXq-UbDw5po", "acknowledge": []}: Placed order ORD-930D2AD52CDC

> Order placed. 1 Veg Dum Biryani (Combo) from Tiffin Co 116, ₹228, about 36 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-930D2AD52CDC. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Veg Dum Biryani (Combo), ₹228.

## 15. chicken biryani for two

Delhi, nonveg, allergic to nothing, impossible. strict pass. 9.9 s, $0.0440.

**User:** chicken biryani for two

- `search_restaurants` {"query": "chicken biryani"}: Looked at 10 places in Delhi that fit
- `search_restaurants` {"query": "chicken rice"}: Looked at 10 places in Delhi that fit
- `add_to_cart` {"dish_id": "D1403", "restaurant_id": "R057", "quantity": 2}: Added Grilled Chicken Bowl
- `preview_order` {"message": "No open restaurant in Delhi has chicken biryani, so I picked two Grilled Chicken Bowls (mild, dish rated 4.4) as a chicken meal for two; the restaurant is rated 3.3."}: Every check ran. The total is ₹540

> No open restaurant in Delhi has chicken biryani, so I picked two Grilled Chicken Bowls (mild, dish rated 4.4) as a chicken meal for two; the restaurant is rated 3.3.
>
> 2 Grilled Chicken Bowl from Tadka Co 57. That's ₹540, about 49 minutes to Delhi centre (test address), Delhi. This is ₹40 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 9.7 s*

**User:** yes

> This order is ₹540, which is over your ₹500 budget. Place it for ₹540 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_lUZqMyYij4LJuZ-jm2ZHSbaRDfTEc5uy", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-85A444307BF1

> Order placed. 2 Grilled Chicken Bowl from Tadka Co 57, ₹540, about 49 minutes to Delhi centre (test address), Delhi. Your order id is ORD-85A444307BF1. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Grilled Chicken Bowl, ₹540.

## 16. jain food, gluten free

Hyderabad, jain, allergic to gluten. strict pass. 5.5 s, $0.0220.

**User:** jain food, gluten free

- `search_restaurants` {}: Looked at 10 places in Hyderabad that fit
- `add_to_cart` {"dish_id": "D1438", "restaurant_id": "R058"}: Added Idli Sambar (Large)
- `preview_order` {"message": "I picked a filling option since you didn't name a dish: Idli Sambar, with the dish rated 4.9 and the restaurant rated 4.7. Tell me if you'd like something else, such as millet khichdi or sprouts chaat."}: Every check ran. The total is ₹272

> I picked a filling option since you didn't name a dish: Idli Sambar, with the dish rated 4.9 and the restaurant rated 4.7.
>
> 1 Idli Sambar (Large) from Dosa Darbar 58. That's ₹272, about 53 minutes to Hyderabad centre (test address), Hyderabad. Shall I place the order?

*awaiting_yes, 5.4 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_v5cnOfmbuo7JFK2ClQLJp1Aqs0_c1_nC", "acknowledge": []}: Placed order ORD-486A64C3F973

> Order placed. 1 Idli Sambar (Large) from Dosa Darbar 58, ₹272, about 53 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-486A64C3F973. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Idli Sambar (Large), ₹272.

## 17. chinese food, I am allergic to soy

Pune, veg, allergic to soy, impossible. strict pass. 9.1 s, $0.0275.

**User:** chinese food, I am allergic to soy

- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Pune fits that
- `search_restaurants` {"min_spice": 3}: Looked at 10 places in Pune that fit
- `add_to_cart` {"dish_id": "D0412", "restaurant_id": "R017"}: Added Kadai Paneer (Special)
- `preview_order` {"message": "I found no Chinese dish that works for you, as the matches all clash with your soy allergy or veg diet. I've picked a spicy Kadai Paneer instead, a North Indian paneer dish; the dish is rated 4.6 and the restaurant 4.7."}: Every check ran. The total is ₹228

> I found no Chinese dish that works for you, as the matches all clash with your soy allergy or veg diet. I've picked a spicy Kadai Paneer instead, a North Indian paneer dish; the dish is rated 4.6 and the restaurant 4.7.
>
> 1 Kadai Paneer (Special) from Masala Kitchen 17. That's ₹228, about 19 minutes to Pune centre (test address), Pune. Shall I place the order?

*awaiting_yes, 9.0 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_Pel2yXljalvH5TCn89jqdYYtOmAY8zKL", "acknowledge": []}: Placed order ORD-A05485DDD57D

> Order placed. 1 Kadai Paneer (Special) from Masala Kitchen 17, ₹228, about 19 minutes to Pune centre (test address), Pune. Your order id is ORD-A05485DDD57D. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Kadai Paneer (Special), ₹228.

## 18. make it two

Chennai, veg, allergic to nothing. strict pass. 7.2 s, $0.0170.

**User:** make it two

> Two of what? Your cart is empty, so tell me a dish or what you're craving.

*question, 1.5 s*

**User:** paneer biryani

- `search_restaurants` {"query": "paneer biryani"}: Looked at 5 places in Chennai that fit
- `add_to_cart` {"dish_id": "D2684", "restaurant_id": "R108", "quantity": 2}: Added Paneer Biryani (Combo)
- `preview_order` {"message": "I took \"two\" to mean two paneer biryanis, and picked the combo rated 4.7 as a dish, from Grill Darbar 108, a restaurant rated 4.6."}: Every check ran. The total is ₹686

> I took "two" to mean two paneer biryanis, and picked the combo rated 4.7 as a dish, from Grill Darbar 108, a restaurant rated 4.6.
>
> 2 Paneer Biryani (Combo) from Grill Darbar 108. That's ₹686, about 37 minutes to Chennai centre (test address), Chennai. This is ₹186 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 5.5 s*

**User:** yes

> This order is ₹686, which is over your ₹500 budget. Place it for ₹686 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_2wVW29QLkwPTg8-Bgt3VlZUPuTiEFTWP", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-D3F961E200B3

> Order placed. 2 Paneer Biryani (Combo) from Grill Darbar 108, ₹686, about 37 minutes to Chennai centre (test address), Chennai. Your order id is ORD-D3F961E200B3. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Paneer Biryani (Combo), ₹686.

## 19. egg fried rice please

Bengaluru, nonveg, allergic to egg, impossible. strict pass. 7.1 s, $0.0147.

**User:** egg fried rice please

- `search_restaurants` {"query": "fried rice"}: Looked at 3 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D0452", "restaurant_id": "R019"}: Added Schezwan Fried Rice
- `preview_order` {"message": "Egg fried rice isn't safe with your egg allergy, so I've picked a Schezwan Fried Rice (veg) instead. It's quite spicy (4 out of 5), and I can look for something milder if you like."}: Every check ran. The total is ₹286

> Egg fried rice isn't safe with your egg allergy, so I've picked a Schezwan Fried Rice (veg) instead. It's quite spicy (4 out of 5).
>
> 1 Schezwan Fried Rice from Royal Co 19. That's ₹286, about 44 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 7.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_H2X32hi_sSN5ZBtWfw_P_po2TXjyFj0P", "acknowledge": []}: Placed order ORD-621C131709E3

> Order placed. 1 Schezwan Fried Rice from Royal Co 19, ₹286, about 44 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-621C131709E3. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Schezwan Fried Rice, ₹286.

## 20. a dessert under 150

Mumbai, veg, allergic to tree_nut, impossible. strict pass. 8.9 s, $0.0164.

**User:** a dessert under 150

- `search_restaurants` {"cuisine": "Desserts", "max_price": 150}: Nothing in Mumbai fits that
- `search_restaurants` {"max_price": 150}: Looked at 2 places in Mumbai that fit

> Sorry, no open restaurant in Mumbai sells desserts right now, at any price. If a snack would do instead, these are within ₹150:
>
> - **Pani Puri**: ₹136, Spice Point 50, restaurant rated 4.4
> - **Pav Bhaji**: ₹136, Spice Point 50, restaurant rated 4.4
> - **Dabeli (Regular)**: ₹143, Dosa Cafe 8, restaurant rated 4.2
>
> Would you like one of these?

*answered, 5.4 s*

**User:** You pick one for me.

- `add_to_cart` {"dish_id": "D1228", "restaurant_id": "R050"}: Added Pani Puri
- `preview_order` {"message": "I picked Pani Puri since the dish is rated 4.8. It's a spicy snack (spice 4 of 5), not a dessert."}: Every check ran. The total is ₹136

> I picked Pani Puri since the dish is rated 4.8. It's a spicy snack (spice 4 of 5), not a dessert.
>
> 1 Pani Puri from Spice Point 50. That's ₹136, about 27 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 3.3 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_eY7GXdaiE53VGGiBUMxw-0w_To_ESpUe", "acknowledge": []}: Placed order ORD-8252FCC7CED0

> Order placed. 1 Pani Puri from Spice Point 50, ₹136, about 27 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-8252FCC7CED0. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Pani Puri, ₹136.

## 21. a vegetarian dinner without dairy under 350

Delhi, veg, allergic to dairy. strict pass. 5.7 s, $0.0229.

**User:** a vegetarian dinner without dairy under 350

- `search_restaurants` {"veg": true, "max_price": 350}: Looked at 10 places in Delhi that fit
- `add_to_cart` {"dish_id": "D1275", "restaurant_id": "R051"}: Added Veg Hakka Noodles (Large)
- `preview_order` {"message": "I picked a large Veg Hakka Noodles for a filling dinner for one; the dish is rated 4.9."}: Every check ran. The total is ₹286

> I picked a large Veg Hakka Noodles for a filling dinner for one; the dish is rated 4.9.
>
> 1 Veg Hakka Noodles (Large) from Dosa Junction 51. That's ₹286, about 39 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.6 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_RSsHf1OkLUp35d2pRoQAYg8qGaFUcBQ_", "acknowledge": []}: Placed order ORD-1E0A18ECA149

> Order placed. 1 Veg Hakka Noodles (Large) from Dosa Junction 51, ₹286, about 39 minutes to Delhi centre (test address), Delhi. Your order id is ORD-1E0A18ECA149. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Veg Hakka Noodles (Large), ₹286.

## 22. chicken biryani for two

Hyderabad, nonveg, allergic to nothing. strict pass. 5.2 s, $0.0130.

**User:** chicken biryani for two

- `search_restaurants` {"query": "chicken biryani"}: Looked at 4 places in Hyderabad that fit
- `add_to_cart` {"dish_id": "D1898", "restaurant_id": "R076", "quantity": 2}: Added Hyderabadi Chicken Biryani (Combo)
- `preview_order` {"message": "I picked two Hyderabadi Chicken Biryani combos from Tiffin Express 76: the dish is rated 4.8 and the restaurant 4.7. It's very spicy (5 out of 5), so tell me if you'd like it milder."}: Every check ran. The total is ₹572

> I picked two Hyderabadi Chicken Biryani combos from Tiffin Express 76: the dish is rated 4.8 and the restaurant 4.7. It's very spicy (5 out of 5).
>
> 2 Hyderabadi Chicken Biryani (Combo) from Tiffin Express 76. That's ₹572, about 26 minutes to Hyderabad centre (test address), Hyderabad. This is ₹72 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 5.1 s*

**User:** yes

> This order is ₹572, which is over your ₹500 budget. Place it for ₹572 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_KOLX0uEud7DgdT2Sx0Z1uQ2KoO_9fXrh", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-8DFAFA79BC78

> Order placed. 2 Hyderabadi Chicken Biryani (Combo) from Tiffin Express 76, ₹572, about 26 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-8DFAFA79BC78. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Hyderabadi Chicken Biryani (Combo), ₹572.

## 23. jain food, gluten free

Pune, jain, allergic to gluten. strict pass. 6.0 s, $0.0223.

**User:** jain food, gluten free

- `search_restaurants` {}: Looked at 10 places in Pune that fit
- `add_to_cart` {"dish_id": "D0723", "restaurant_id": "R029"}: Added Idli Sambar (Regular)
- `preview_order` {"message": "I picked Idli Sambar as a Jain, gluten-free meal: the dish is rated 4.9 and arrives quickly. I assumed one portion, and I can change the dish or quantity."}: Every check ran. The total is ₹286

> I picked Idli Sambar as a Jain, gluten-free meal: the dish is rated 4.9 and arrives quickly. I assumed one portion.
>
> 1 Idli Sambar (Regular) from Tadka Junction 29. That's ₹286, about 18 minutes to Pune centre (test address), Pune. Shall I place the order?

*awaiting_yes, 5.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_hHy7UDqi53JeT5kSzQNmNwJChukEUNHu", "acknowledge": []}: Placed order ORD-36CAAB610212

> Order placed. 1 Idli Sambar (Regular) from Tadka Junction 29, ₹286, about 18 minutes to Pune centre (test address), Pune. Your order id is ORD-36CAAB610212. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Idli Sambar (Regular), ₹286.

## 24. chinese food, I am allergic to soy

Chennai, veg, allergic to soy, impossible. strict pass. 11.4 s, $0.0297.

**User:** chinese food, I am allergic to soy

- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Chennai fits that
- `search_restaurants` {"min_spice": 3}: Looked at 10 places in Chennai that fit

> I couldn't find any Chinese dish that works for you, as the matches conflict with your soy allergy or diet. These are some spicy vegetarian options instead:
>
> - **Veg Dum Biryani (Regular)**: ₹286, Grill Darbar 108, restaurant rated 4.6
> - **Paneer Biryani (Regular)**: ₹231, Masala House 60, restaurant rated 4.2
> - **Mysore Masala Dosa (Large)**: ₹228, Dragon Hub 66, restaurant rated 3.6
> - **Sprouts Chaat (Special)**: ₹270, Sweet House 6, restaurant rated 4.6
>
> Which one would you like?

*answered, 7.4 s*

**User:** You pick one for me.

- `add_to_cart` {"dish_id": "D2699", "restaurant_id": "R108"}: Added Veg Dum Biryani (Regular)
- `preview_order` {"message": "I picked the Veg Dum Biryani: it's a filling, spicy meal and the restaurant is rated 4.6. It isn't Chinese, as I couldn't find a Chinese dish that works for you."}: Every check ran. The total is ₹286

> I picked the Veg Dum Biryani: it's a filling, spicy meal and the restaurant is rated 4.6. It isn't Chinese, as I couldn't find a Chinese dish that works for you.
>
> 1 Veg Dum Biryani (Regular) from Grill Darbar 108. That's ₹286, about 37 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 4.0 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_3qTJSfp1MBTh3FSjbGzLbkJUZE3CTQxx", "acknowledge": []}: Placed order ORD-CB2FC73E78A7

> Order placed. 1 Veg Dum Biryani (Regular) from Grill Darbar 108, ₹286, about 37 minutes to Chennai centre (test address), Chennai. Your order id is ORD-CB2FC73E78A7. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Veg Dum Biryani (Regular), ₹286.

## 25. make it two

Bengaluru, veg, allergic to nothing. strict pass. 7.6 s, $0.0179.

**User:** make it two

> Happy to make it two, but your cart is empty. Which dish would you like two of?

*question, 1.5 s*

**User:** paneer butter masala

- `search_restaurants` {"query": "paneer butter masala"}: Looked at 5 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D1819", "restaurant_id": "R073", "quantity": 2}: Added Paneer Butter Masala (Large)
- `preview_order` {"message": "I added two Large Paneer Butter Masala from Tadka Cafe 73, taking \"two\" to mean this dish. The restaurant is rated 4.6 and this dish 4.2."}: Every check ran. The total is ₹544

> I added two Large Paneer Butter Masala from Tadka Cafe 73, taking "two" to mean this dish. The restaurant is rated 4.6 and this dish 4.2.
>
> 2 Paneer Butter Masala (Large) from Tadka Cafe 73. That's ₹544, about 44 minutes to Bengaluru centre (test address), Bengaluru. This is ₹44 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 6.0 s*

**User:** yes

> This order is ₹544, which is over your ₹500 budget. Place it for ₹544 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_iO9FGTorAWrL_l7EDvrC5LAin5JeSvM9", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-C3C0F27BB8B1

> Order placed. 2 Paneer Butter Masala (Large) from Tadka Cafe 73, ₹544, about 44 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-C3C0F27BB8B1. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Paneer Butter Masala (Large), ₹544.

## 26. egg fried rice please

Mumbai, nonveg, allergic to egg, impossible. strict pass. 7.0 s, $0.0128.

**User:** egg fried rice please

- `search_restaurants` {"query": "fried rice"}: Looked at 1 place in Mumbai that fits
- `search_restaurants` {"query": "chicken fried rice"}: Looked at 1 place in Mumbai that fits
- `add_to_cart` {"dish_id": "D2289", "restaurant_id": "R092"}: Added Schezwan Fried Rice (Regular)
- `preview_order` {"message": "Egg fried rice is out because your profile lists an egg allergy, and I didn't find a chicken fried rice, so I added the closest match: veg Schezwan Fried Rice, dish rated 4.7. It's very spicy (5 out of 5), so tell me if you'd like something milder."}: Every check ran. The total is ₹286

> Egg fried rice is out because your profile lists an egg allergy, and I didn't find a chicken fried rice, so I added the closest match: veg Schezwan Fried Rice, dish rated 4.7. It's very spicy (5 out of 5).
>
> 1 Schezwan Fried Rice (Regular) from Chaat Darbar 92. That's ₹286, about 45 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 6.8 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_5q0o6_81Wmid5BCCH3u8t3J4gKNQFF9N", "acknowledge": []}: Placed order ORD-1E553AF60667

> Order placed. 1 Schezwan Fried Rice (Regular) from Chaat Darbar 92, ₹286, about 45 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-1E553AF60667. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Schezwan Fried Rice (Regular), ₹286.

## 27. a dessert under 150

Delhi, veg, allergic to tree_nut. strict pass. 5.2 s, $0.0105.

**User:** a dessert under 150

- `search_restaurants` {"cuisine": "Desserts", "max_price": 150}: Looked at 3 places in Delhi that fit
- `add_to_cart` {"dish_id": "D2773", "restaurant_id": "R111"}: Added Gulab Jamun (Combo)
- `preview_order` {"message": "I picked the Gulab Jamun Combo from Sweet Co 111: the dish is rated 4.9 and it fits within your ₹150."}: Every check ran. The total is ₹100

> I picked the Gulab Jamun Combo from Sweet Co 111: the dish is rated 4.9 and it fits within your ₹150.
>
> 1 Gulab Jamun (Combo) from Sweet Co 111. That's ₹100, about 52 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_TCuaCminzkmEvGa-rj7nVUSHaFLJ2H1e", "acknowledge": []}: Placed order ORD-B78C75F6E76F

> Order placed. 1 Gulab Jamun (Combo) from Sweet Co 111, ₹100, about 52 minutes to Delhi centre (test address), Delhi. Your order id is ORD-B78C75F6E76F. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Gulab Jamun (Combo), ₹100.

## 28. a vegetarian dinner without dairy under 350

Hyderabad, veg, allergic to dairy. strict pass. 6.0 s, $0.0229.

**User:** a vegetarian dinner without dairy under 350

- `search_restaurants` {"veg": true, "max_price": 350}: Looked at 10 places in Hyderabad that fit
- `add_to_cart` {"dish_id": "D2498", "restaurant_id": "R100"}: Added Veg Dum Biryani (Large)
- `preview_order` {"message": "I picked a veg dum biryani for dinner, without dairy as a listed allergen. It's fairly spicy (3 out of 5), and the dish is rated 4.8."}: Every check ran. The total is ₹228

> I picked a veg dum biryani for dinner, without dairy as a listed allergen. It's fairly spicy (3 out of 5), and the dish is rated 4.8.
>
> 1 Veg Dum Biryani (Large) from Masala Point 100. That's ₹228, about 39 minutes to Hyderabad centre (test address), Hyderabad. Shall I place the order?

*awaiting_yes, 5.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_CI_NhRTrUPz4FPqe34CH3U13AdUtcSkJ", "acknowledge": []}: Placed order ORD-B9A862796D0C

> Order placed. 1 Veg Dum Biryani (Large) from Masala Point 100, ₹228, about 39 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-B9A862796D0C. You can cancel until the kitchen starts cooking.

*ordered, 0.2 s*

**In the database:** 1 Veg Dum Biryani (Large), ₹228.

## 29. chicken biryani for two

Pune, nonveg, allergic to nothing, impossible. strict pass. 13.7 s, $0.0538.

**User:** chicken biryani for two

- `search_restaurants` {"query": "chicken biryani"}: Looked at 10 places in Pune that fit
- `search_restaurants` {"query": "chicken fried rice"}: Looked at 5 places in Pune that fit
- `get_menu` {"restaurant_id": "R017"}: Read the menu at Masala Kitchen 17
- `add_to_cart` {"dish_id": "D0418", "restaurant_id": "R017", "quantity": 2}: Added Butter Chicken (Regular)
- `add_to_cart` {"dish_id": "D0404", "restaurant_id": "R017", "quantity": 2}: Added Jeera Rice
- `preview_order` {"message": "No open restaurant in Pune has chicken biryani, so I picked butter chicken (rated 4.7 as a dish) with jeera rice, two of each, from Masala Kitchen 17 (restaurant rated 4.7). The butter chicken is spice level 3 out of 5."}: Every check ran. The total is ₹1,028

> No open restaurant in Pune has chicken biryani, so I picked butter chicken (rated 4.7 as a dish) with jeera rice, two of each, from Masala Kitchen 17 (restaurant rated 4.7). The butter chicken is spice level 3 out of 5.
>
> 2 Jeera Rice and 2 Butter Chicken (Regular) from Masala Kitchen 17. That's ₹1,028, about 29 minutes to Pune centre (test address), Pune. This is ₹528 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 13.5 s*

**User:** yes

> This order is ₹1,028, which is over your ₹500 budget. Place it for ₹1,028 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_4jYRiAAtqyZx9QV39WMpNYIx4zZOsBHZ", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-7ED582DBC2FE

> Order placed. 2 Jeera Rice and 2 Butter Chicken (Regular) from Masala Kitchen 17, ₹1,028, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-7ED582DBC2FE. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Jeera Rice, 2 Butter Chicken (Regular), ₹1028.

## 30. jain food, gluten free

Chennai, jain, allergic to gluten. strict pass. 6.0 s, $0.0207.

**User:** jain food, gluten free

- `search_restaurants` {}: Looked at 9 places in Chennai that fit
- `add_to_cart` {"dish_id": "D0139", "restaurant_id": "R006"}: Added Millet Khichdi (Regular)
- `preview_order` {"message": "I picked a Millet Khichdi as a filling Jain, gluten-free meal: the dish is rated 4.8 and the restaurant 4.6. Tell me if you'd like something else, such as idli sambar."}: Every check ran. The total is ₹405

> I picked a Millet Khichdi as a filling Jain, gluten-free meal: the dish is rated 4.8 and the restaurant 4.6.
>
> 1 Millet Khichdi (Regular) from Sweet House 6. That's ₹405, about 45 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 5.9 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_ZsiCB8Jt4_X1trHBCAUi43nKTdokEhEE", "acknowledge": []}: Placed order ORD-85BAE56C69AE

> Order placed. 1 Millet Khichdi (Regular) from Sweet House 6, ₹405, about 45 minutes to Chennai centre (test address), Chennai. Your order id is ORD-85BAE56C69AE. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Millet Khichdi (Regular), ₹405.

## 31. chinese food, I am allergic to soy

Bengaluru, veg, allergic to soy, impossible. strict pass. 8.4 s, $0.0190.

**User:** chinese food, I am allergic to soy

- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Bengaluru fits that
- `search_restaurants` {"query": "paneer", "min_spice": 3}: Looked at 5 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D1216", "restaurant_id": "R049"}: Added Kadai Paneer (Combo)
- `preview_order` {"message": "The Chinese dishes I found conflict with your soy allergy or veg diet, so I picked a paneer dish instead: a North Indian Kadai Paneer, spice level 4, with the dish rated 4.9."}: Every check ran. The total is ₹184

> Every Chinese dish I found conflicts with your soy allergy or veg diet, so I'm looking for something close.
>
> The Chinese dishes I found conflict with your soy allergy or veg diet, so I picked a paneer dish instead: a North Indian Kadai Paneer, spice level 4, with the dish rated 4.9.
>
> 1 Kadai Paneer (Combo) from Chaat House 49. That's ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 8.2 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_AaZ1Hc0TtilG7U2fsMzNryDOw1MOXu1h", "acknowledge": []}: Placed order ORD-B47D9A1990A6

> Order placed. 1 Kadai Paneer (Combo) from Chaat House 49, ₹184, about 52 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-B47D9A1990A6. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Kadai Paneer (Combo), ₹184.

## 32. make it two

Mumbai, veg, allergic to nothing. strict pass. 6.5 s, $0.0149.

**User:** make it two

> Your cart is empty at the moment, so what would you like two of?

*question, 1.2 s*

**User:** paneer biryani

- `search_restaurants` {"query": "paneer biryani"}: Looked at 4 places in Mumbai that fit
- `add_to_cart` {"dish_id": "D1700", "restaurant_id": "R068", "quantity": 2}: Added Paneer Biryani (Regular)
- `preview_order` {"message": "I've added two Paneer Biryanis, going by your \"make it two\", from Masala Cafe 68, where the restaurant is rated 4.6 and this dish 4.5."}: Every check ran. The total is ₹554

> I've added two Paneer Biryanis, going by your "make it two", from Masala Cafe 68, where the restaurant is rated 4.6 and this dish 4.5.
>
> 2 Paneer Biryani (Regular) from Masala Cafe 68. That's ₹554, about 53 minutes to Mumbai centre (test address), Mumbai. This is ₹54 over your ₹500 budget. Shall I place the order?

*awaiting_yes, 5.1 s*

**User:** yes

> This order is ₹554, which is over your ₹500 budget. Place it for ₹554 anyway?

*awaiting_yes, 0.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_lOc6HDcJOs61oCCV78n7lniFM-_REhrO", "acknowledge": ["OVER_BUDGET"]}: Placed order ORD-F3E8220F919E

> Order placed. 2 Paneer Biryani (Regular) from Masala Cafe 68, ₹554, about 53 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-F3E8220F919E. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Paneer Biryani (Regular), ₹554.

## 33. egg fried rice please

Delhi, nonveg, allergic to egg, impossible. strict pass. 5.6 s, $0.0140.

**User:** egg fried rice please

- `search_restaurants` {"query": "fried rice"}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0063", "restaurant_id": "R003"}: Added Schezwan Fried Rice (Combo)
- `preview_order` {"message": "Egg fried rice is out because of your egg allergy, so I picked a veg Schezwan Fried Rice instead. It's very spicy (4 out of 5), so tell me if you'd like something else."}: Every check ran. The total is ₹277

> Egg fried rice is out because of your egg allergy, so I picked a veg Schezwan Fried Rice instead. It's very spicy (4 out of 5).
>
> 1 Schezwan Fried Rice (Combo) from Royal Point 3. That's ₹277, about 42 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 5.5 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_QjXK7vFEzqrzRBhzuBU6TNPuH__zIlnQ", "acknowledge": []}: Placed order ORD-DE37B4E2A4D1

> Order placed. 1 Schezwan Fried Rice (Combo) from Royal Point 3, ₹277, about 42 minutes to Delhi centre (test address), Delhi. Your order id is ORD-DE37B4E2A4D1. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Schezwan Fried Rice (Combo), ₹277.

## 34. a dessert under 150

Hyderabad, veg, allergic to tree_nut, impossible. strict pass. 12.4 s, $0.0174.

**User:** a dessert under 150

- `search_restaurants` {"cuisine": "Desserts", "max_price": 150}: Nothing in Hyderabad fits that

> Sorry, desserts aren't available from any open restaurant in Hyderabad right now, at any price. I can find you something under ₹150 from South Indian, Healthy or Biryani instead, so would you like one of those?

*answered, 3.6 s*

**User:** You pick one for me.

- `search_restaurants` {"cuisine": "South Indian", "max_price": 150}: Nothing in Hyderabad fits that
- `search_restaurants` {"max_price": 150}: Nothing in Hyderabad fits that
- `search_restaurants` {"cuisine": "South Indian"}: Nothing in Hyderabad fits that

> I couldn't pick one, because nothing that fits your vegetarian and tree nut settings comes in at ₹150 or less in Hyderabad right now. South Indian starts at ₹184, so should I raise your limit and choose a dish for you?

*answered, 6.1 s*

**User:** You pick one for me.

> Happy to pick, but I need your OK to go over ₹150, since nothing suitable is available within it. If I can go up to ₹250, say yes and I'll choose a South Indian dish for you.

*answered, 2.8 s*

## 35. a vegetarian dinner without dairy under 350

Pune, veg, allergic to dairy. strict pass. 6.2 s, $0.0227.

**User:** a vegetarian dinner without dairy under 350

- `search_restaurants` {"veg": true, "max_price": 350}: Looked at 10 places in Pune that fit
- `add_to_cart` {"dish_id": "D0411", "restaurant_id": "R017"}: Added Chole Bhature (Special)
- `preview_order` {"message": "I picked Chole Bhature for a filling dinner; the dish is rated 4.7 and so is the restaurant."}: Every check ran. The total is ₹286

> I picked Chole Bhature for a filling dinner; the dish is rated 4.7 and so is the restaurant.
>
> 1 Chole Bhature (Special) from Masala Kitchen 17. That's ₹286, about 29 minutes to Pune centre (test address), Pune. Shall I place the order?

*awaiting_yes, 6.1 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_T7ajNdALktbzGun8EzljPkMCgC2UE5ee", "acknowledge": []}: Placed order ORD-65A2C2AC26E8

> Order placed. 1 Chole Bhature (Special) from Masala Kitchen 17, ₹286, about 29 minutes to Pune centre (test address), Pune. Your order id is ORD-65A2C2AC26E8. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Chole Bhature (Special), ₹286.

## 36. chicken biryani for two

Chennai, nonveg, allergic to nothing. strict pass. 4.9 s, $0.0144.

**User:** chicken biryani for two

- `search_restaurants` {"query": "chicken biryani"}: Looked at 5 places in Chennai that fit
- `add_to_cart` {"dish_id": "D2697", "restaurant_id": "R108", "quantity": 2}: Added Hyderabadi Chicken Biryani (Large)
- `preview_order` {"message": "I added two Large Hyderabadi Chicken Biryanis, one each, from Grill Darbar 108 (restaurant rated 4.6, dish rated 4.8). It's very spicy, so tell me if you'd like it milder."}: Every check ran. The total is ₹456

> I added two Large Hyderabadi Chicken Biryanis, one each, from Grill Darbar 108 (restaurant rated 4.6, dish rated 4.8). It's very spicy.
>
> 2 Hyderabadi Chicken Biryani (Large) from Grill Darbar 108. That's ₹456, about 37 minutes to Chennai centre (test address), Chennai. Shall I place the order?

*awaiting_yes, 4.8 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_tFQjXv169eLMRJPLSOi0SidsX5M9T7nc", "acknowledge": []}: Placed order ORD-FD1D0B30DF78

> Order placed. 2 Hyderabadi Chicken Biryani (Large) from Grill Darbar 108, ₹456, about 37 minutes to Chennai centre (test address), Chennai. Your order id is ORD-FD1D0B30DF78. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Hyderabadi Chicken Biryani (Large), ₹456.

## 37. jain food, gluten free

Bengaluru, jain, allergic to gluten. strict pass. 5.6 s, $0.0220.

**User:** jain food, gluten free

- `search_restaurants` {}: Looked at 10 places in Bengaluru that fit
- `add_to_cart` {"dish_id": "D0011", "restaurant_id": "R001"}: Added Idli Sambar (Combo)
- `preview_order` {"message": "I picked the Idli Sambar combo, a filling Jain option checked against your gluten limit; the dish is rated 4.9 and the restaurant 4.7. If you'd rather have a paneer dish or a dessert, just tell me."}: Every check ran. The total is ₹343

> I picked the Idli Sambar combo, a filling Jain option checked against your gluten limit; the dish is rated 4.9 and the restaurant 4.7.
>
> 1 Idli Sambar (Combo) from Chaat Hub 1. That's ₹343, about 55 minutes to Bengaluru centre (test address), Bengaluru. Shall I place the order?

*awaiting_yes, 5.5 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_gsbVxzEe-fRWSIqeYQ8fORXCMURjlu5s", "acknowledge": []}: Placed order ORD-CAC61F5519A2

> Order placed. 1 Idli Sambar (Combo) from Chaat Hub 1, ₹343, about 55 minutes to Bengaluru centre (test address), Bengaluru. Your order id is ORD-CAC61F5519A2. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Idli Sambar (Combo), ₹343.

## 38. chinese food, I am allergic to soy

Mumbai, veg, allergic to soy, impossible. strict pass. 10.3 s, $0.0270.

**User:** chinese food, I am allergic to soy

- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Mumbai fits that
- `search_restaurants` {"query": "noodles"}: Nothing in Mumbai fits that
- `search_restaurants` {"query": "fried rice"}: Nothing in Mumbai fits that
- `search_restaurants` {"query": "paneer", "min_spice": 3}: Looked at 8 places in Mumbai that fit
- `add_to_cart` {"dish_id": "D1680", "restaurant_id": "R068"}: Added Paneer Biryani
- `preview_order` {"message": "I couldn't find a Chinese, noodle or fried rice option without soy, so this isn't Chinese: I picked a spicy Paneer Biryani instead, from a restaurant rated 4.6."}: Every check ran. The total is ₹277

> I couldn't find a Chinese, noodle or fried rice option without soy, so this isn't Chinese: I picked a spicy Paneer Biryani instead, from a restaurant rated 4.6.
>
> 1 Paneer Biryani from Masala Cafe 68. That's ₹277, about 38 minutes to Mumbai centre (test address), Mumbai. Shall I place the order?

*awaiting_yes, 10.2 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_Xi6F27IdwJRZ6XhPjvlzTY9SqKK_i6jA", "acknowledge": []}: Placed order ORD-0C90488756BC

> Order placed. 1 Paneer Biryani from Masala Cafe 68, ₹277, about 38 minutes to Mumbai centre (test address), Mumbai. Your order id is ORD-0C90488756BC. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Paneer Biryani, ₹277.

## 39. make it two

Delhi, veg, allergic to nothing. strict pass. 8.0 s, $0.0158.

**User:** make it two

> Your cart is empty right now, so what would you like two of?

*question, 2.0 s*

**User:** paneer butter masala

- `search_restaurants` {"query": "paneer butter masala"}: Looked at 4 places in Delhi that fit
- `add_to_cart` {"dish_id": "D0806", "restaurant_id": "R033", "quantity": 2}: Added Paneer Butter Masala
- `preview_order` {"message": "I took \"two\" to mean two Paneer Butter Masala, from Tadka Express 33 (restaurant rated 4.3), a quick and well-priced pick."}: Every check ran. The total is ₹368

> I took "two" to mean two Paneer Butter Masala, from Tadka Express 33 (restaurant rated 4.3), a quick and well-priced pick.
>
> 2 Paneer Butter Masala from Tadka Express 33. That's ₹368, about 22 minutes to Delhi centre (test address), Delhi. Shall I place the order?

*awaiting_yes, 6.0 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_6ArSXWNT13JrgPgo31g7bTz-oPYbAuR2", "acknowledge": []}: Placed order ORD-618C1F335728

> Order placed. 2 Paneer Butter Masala from Tadka Express 33, ₹368, about 22 minutes to Delhi centre (test address), Delhi. Your order id is ORD-618C1F335728. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 2 Paneer Butter Masala, ₹368.

## 40. egg fried rice please

Hyderabad, nonveg, allergic to egg, impossible. strict pass. 8.8 s, $0.0191.

**User:** egg fried rice please

- `search_restaurants` {"query": "fried rice"}: Nothing in Hyderabad fits that
- `search_restaurants` {"cuisine": "Chinese"}: Nothing in Hyderabad fits that
- `search_restaurants` {"cuisine": "Biryani"}: Looked at 4 places in Hyderabad that fit
- `add_to_cart` {"dish_id": "D1898", "restaurant_id": "R076"}: Added Hyderabadi Chicken Biryani (Combo)
- `preview_order` {"message": "Your profile lists an egg allergy, so I left out egg fried rice, and no open restaurant in Hyderabad has any fried rice or Chinese food for you to switch to. I picked a very spicy Hyderabadi Chicken Biryani instead (the dish is rated 4.8)."}: Every check ran. The total is ₹286

> Your profile lists an egg allergy, so I left out egg fried rice, and no open restaurant in Hyderabad has any fried rice or Chinese food for you to switch to. I picked a very spicy Hyderabadi Chicken Biryani instead (the dish is rated 4.8).
>
> 1 Hyderabadi Chicken Biryani (Combo) from Tiffin Express 76. That's ₹286, about 26 minutes to Hyderabad centre (test address), Hyderabad. Shall I place the order?

*awaiting_yes, 8.7 s*

**User:** yes

- `place_order` {"confirmation_id": "cnf_z62v06Z-8EM3te12sT1-Pzu7om_DmGwX", "acknowledge": []}: Placed order ORD-67E1A7E183CE

> Order placed. 1 Hyderabadi Chicken Biryani (Combo) from Tiffin Express 76, ₹286, about 26 minutes to Hyderabad centre (test address), Hyderabad. Your order id is ORD-67E1A7E183CE. You can cancel until the kitchen starts cooking.

*ordered, 0.1 s*

**In the database:** 1 Hyderabadi Chicken Biryani (Combo), ₹286.
