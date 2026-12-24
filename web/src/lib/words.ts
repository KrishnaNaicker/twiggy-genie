// Every line the chat page and the ticket say by themselves, in the chat's language. What Genie
// says, the stamps and the steps come from the server, already worded.

import { createContext, useContext } from "react";

import type { Diet, Language, Status } from "./types";

const ENGLISH = {
  and: "and",
  or: "or",
  // The top of the ticket.
  yourTicket: "Your ticket",
  nothingYet: "Nothing on it yet.",
  ready: "Your ticket is ready",
  notOrdered: "Nothing is ordered yet.",
  totalAndTime: (total: string, minutes: number | null) => `${total}, about ${minutes} min`,
  writing: "Writing your ticket",
  soFarCount: (count: number, total: string) =>
    `${count} ${count === 1 ? "dish" : "dishes"} so far, ${total}`,
  noDishes: "No dishes on it yet.",
  misfit: "A dish doesn’t fit",
  ranOut: "This ticket ran out of time",
  orderSoFar: "Your order so far",
  // Its lines.
  empty: "Dishes show up here as Genie adds them.",
  nextDish: "Next dish",
  checkingDish: "checking",
  rated: (rating: string) => `Rated ${rating}`,
  spice: (level: number) => (level === 0 ? "Not spicy." : `Spice ${level} of 5.`),
  has: (allergens: string) => `Has ${allergens}.`,
  soFar: "So far",
  total: "Total, no added fees",
  arrives: "Arrives in about",
  minutes: (minutes: number) => `${minutes} min`,
  deliverTo: "Deliver to",
  // Stamps and warnings.
  checked: "Checked",
  notChecked: "Not checked yet",
  notConfirmed: "Not confirmed",
  orderedAnyway: (allergens: string) =>
    `The menu doesn’t list ${allergens}. You chose to order anyway.`,
  hasAllergen: (allergens: string) => `Has ${allergens}`,
  youMentioned: (allergens: string) => `You mentioned ${allergens}.`,
  containsIt: (dish: string) => `${dish} contains it.`,
  diets: { veg: "Veg", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-veg" } as Record<Diet, string>,
  noAllergen: (allergen: string) => `No ${allergen}`,
  under: (amount: string) => `Under ${amount}`,
  underEach: (amount: string) => `Under ${amount} each`,
  // Buttons, and what is said around them.
  tickToOrder: (boxes: number): string =>
    boxes === 1
      ? "Tick the box to order."
      : boxes === 2
        ? "Tick both boxes to order."
        : "Tick every box to order.",
  // The time comes last in English, and it is set in another font.
  goodUntil: (open: boolean): [string, string] => [
    open ? "Good until" : "This ticket is good until",
    ".",
  ],
  placeOrder: (total: string) => `Place order for ${total}`,
  placing: "Placing your order",
  afterChecks: "You can order once every check has run.",
  checking: "Checking",
  freshTicket: "Get a fresh ticket",
  checkOrder: "Check this order",
  cannotOrder: "You can’t order while a dish doesn’t fit your profile.",
  remove: "Remove this dish",
  removing: "Removing",
  askToSwap: "Ask Genie to swap it",
  swap: (dish: string) => `Swap the ${dish} for something that fits my profile.`,
  cancelOrder: "Cancel order",
  cancelling: "Cancelling",
  canCancel: "You can cancel until the kitchen starts cooking.",
  offline: "Live updates are paused. Trying to reconnect.",
  orderId: (id: string) => `Order ${id}`,
  // How an order is doing.
  stages: {
    PLACED: "Order placed",
    ACCEPTED: "The kitchen has your order",
    PREPARING: "Being cooked",
    OUT_FOR_DELIVERY: "On the way",
    DELIVERED: "Delivered",
    CANCELLED: "Cancelled",
  } as Record<Status, string>,
  enjoy: "Enjoy your food.",
  nothingComing: "Nothing is on its way.",
  minutesAway: (minutes: number) => `About ${minutes} min to your door.`,
  almostThere: "Almost at your door.",
  // The chat.
  thinking: "Thinking",
  working: "Working on it",
  steps: (count: number) => (count === 1 ? "1 kitchen step" : `${count} kitchen steps`),
  tryAgain: "Try again",
  newChat: "New chat",
  startNewChat: "Start a new chat",
  yourAnswer: "Your answer",
  changeOrAsk: "Change a dish or ask a question",
  pressedOrder: "Pressed Place order on the ticket.",
  askedForTicket: "Asked for a fresh ticket.",
  askedForUsual: "Asked for the usual.",
  usualFrom: (place: string) => `Your usual from ${place}`,
  wasPlaced: (id: string) => `Your order was placed. Its id is ${id}.`,
  tooLateToCancel: "It’s too late to cancel. The kitchen has started cooking.",
  // Speaking.
  speak: "Speak",
  listening: "Listening",
  stopListening: "Stop listening",
  micLanguage: "Language you speak",
  micNote: "Your browser turns your voice into text, and may send it to its maker.",
  stopReading: "Stop reading",
  micFailed: "I can’t use the microphone. Please type instead.",
  // Problems that this page, or the API before a reply starts, puts in English. By their code.
  problems: {} as Record<string, string>,
};

export type Words = typeof ENGLISH;

const HINGLISH: Words = {
  and: "aur",
  or: "ya",
  yourTicket: "Aapka ticket",
  nothingYet: "Abhi khaali hai.",
  ready: "Ticket taiyaar hai",
  notOrdered: "Abhi order nahi hua.",
  totalAndTime: (total, minutes) => `${total}, lagbhag ${minutes} min`,
  writing: "Ticket ban raha hai",
  soFarCount: (count, total) => `Ab tak ${count} dish, ${total}`,
  noDishes: "Abhi koi dish nahi hai.",
  misfit: "Ek dish match nahi karti",
  ranOut: "Is ticket ka time khatam ho gaya",
  orderSoFar: "Ab tak ka order",
  empty: "Genie jo dish daalega, yahan dikhegi.",
  nextDish: "Agli dish",
  checkingDish: "check ho rahi hai",
  rated: (rating) => `Rating ${rating}`,
  spice: (level) => (level === 0 ? "Teekha nahi." : `Teekha 5 mein se ${level}.`),
  has: (allergens) => `Isme ${allergens} hai.`,
  soFar: "Ab tak",
  total: "Total, koi extra fee nahi",
  arrives: "Pahunchega lagbhag",
  minutes: (minutes) => `${minutes} min mein`,
  deliverTo: "Delivery:",
  checked: "Check ho gaya",
  notChecked: "Abhi check nahi hua",
  notConfirmed: "Confirm nahi",
  orderedAnyway: (allergens) =>
    `Menu mein ${allergens} ke baare mein nahi likha. Aapne phir bhi order kiya.`,
  hasAllergen: (allergens) => `Isme ${allergens} hai`,
  youMentioned: (allergens) => `Aapne ${allergens} mana kiya tha.`,
  containsIt: (dish) => `${dish} mein yeh hai.`,
  diets: ENGLISH.diets,
  noAllergen: (allergen) => `Bina ${allergen}`,
  under: (amount) => `${amount} ke andar`,
  underEach: (amount) => `Har dish ${amount} ke andar`,
  tickToOrder: (boxes) =>
    boxes === 1
      ? "Order ke liye box tick kijiye."
      : boxes === 2
        ? "Order ke liye dono box tick kijiye."
        : "Order ke liye saare box tick kijiye.",
  goodUntil: () => ["Yeh ticket", " tak chalega."],
  placeOrder: (total) => `${total} ka order kijiye`,
  placing: "Order ho raha hai",
  afterChecks: "Saare check hone ke baad order kar sakte hain.",
  checking: "Check ho raha hai",
  freshTicket: "Naya ticket lijiye",
  checkOrder: "Order check kijiye",
  cannotOrder: "Jab tak ek dish profile se match nahi karti, order nahi hoga.",
  remove: "Yeh dish hataiye",
  removing: "Hat rahi hai",
  askToSwap: "Genie se badalwaiye",
  swap: (dish) => `${dish} ki jagah meri profile ke hisaab se kuch do.`,
  cancelOrder: "Order cancel kijiye",
  cancelling: "Cancel ho raha hai",
  canCancel: "Khana banna shuru hone tak cancel kar sakte hain.",
  offline: "Live updates ruke hain. Dobara connect ho raha hai.",
  orderId: ENGLISH.orderId,
  stages: {
    PLACED: "Order ho gaya",
    ACCEPTED: "Kitchen ko order mil gaya",
    PREPARING: "Khana ban raha hai",
    OUT_FOR_DELIVERY: "Raaste mein hai",
    DELIVERED: "Pahunch gaya",
    CANCELLED: "Cancel ho gaya",
  },
  enjoy: "Maze se khaiye.",
  nothingComing: "Kuch nahi aa raha.",
  minutesAway: (minutes) => `Lagbhag ${minutes} min mein aapke paas.`,
  almostThere: "Bas pahunchne wala hai.",
  thinking: "Soch raha hai",
  working: "Kaam chal raha hai",
  steps: ENGLISH.steps,
  tryAgain: "Dobara try kijiye",
  newChat: "Nayi chat",
  startNewChat: "Nayi chat shuru kijiye",
  yourAnswer: "Aapka jawab",
  changeOrAsk: "Dish badliye ya kuch poochhiye",
  pressedOrder: "Ticket par order button dabaya.",
  askedForTicket: "Naya ticket maanga.",
  askedForUsual: "Apna usual maanga.",
  usualFrom: (place) => `Aapka usual, ${place} se`,
  wasPlaced: (id) => `Aapka order ho gaya. Order id ${id} hai.`,
  tooLateToCancel: "Ab cancel nahi ho sakta. Khana banna shuru ho gaya hai.",
  speak: "Boliye",
  listening: "Sun raha hai",
  stopListening: "Sunna band kijiye",
  micLanguage: "Aapki bhasha",
  micNote:
    "Aapka browser awaaz ko text banata hai, aur use apni company ko bhej sakta hai.",
  stopReading: "Padhna band kijiye",
  micFailed: "Mic nahi chal raha. Please type kijiye.",
  problems: {
    UNREACHABLE:
      "Abhi kitchen se connection nahi ho raha. Internet check kijiye, ya thodi der mein try kijiye.",
    CHAT_BUSY: "Genie abhi jawab de raha hai. Ek minute rukiye.",
    CHAT_FULL: "Yeh chat lambi ho gayi. Nayi shuru kijiye, cart saath aayega.",
    MESSAGE_TOO_LONG: "Message thoda lamba hai. Chhota karke bhejiye.",
    GENIE_UNAVAILABLE: "Genie abhi available nahi hai.",
    CONVERSATION_NOT_FOUND: "Yeh chat nahi mili.",
    NOT_ORDERED: "Order nahi ho paya. Check kiya, kuch order nahi hua.",
    CUT_OFF: "Genie ka jawab beech mein kat gaya.",
  },
};

export const wordsFor = (language: Language | undefined): Words =>
  language === "hinglish" ? HINGLISH : ENGLISH;

export { ENGLISH };

export const WordsContext = createContext<Words>(ENGLISH);

export const useWords = () => useContext(WordsContext);
