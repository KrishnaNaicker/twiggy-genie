import type { Diet, Profile } from "./types";

export const DIETS: { id: Diet; label: string }[] = [
  { id: "veg", label: "Veg" },
  { id: "jain", label: "Jain" },
  { id: "eggetarian", label: "Eggetarian" },
  { id: "nonveg", label: "Non-veg" },
];

export const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];

// The allergens that menus list.
export const ALLERGENS = [
  { id: "dairy", label: "Dairy" },
  { id: "gluten", label: "Gluten" },
  { id: "soy", label: "Soy" },
  { id: "peanut", label: "Peanuts" },
  { id: "tree_nut", label: "Tree nuts" },
  { id: "egg", label: "Eggs" },
  { id: "shellfish", label: "Shellfish" },
];

const LISTED = new Set(ALLERGENS.map((allergen) => allergen.id));

/** What the food form holds. Everything is text until it is sent. */
export type FoodDetails = {
  diet: Diet;
  allergens: string[];
  others: string;
  budget: string;
  city: string;
  address: string;
};

export const NO_DETAILS: FoodDetails = {
  diet: "veg",
  allergens: [],
  others: "",
  budget: "500",
  city: "",
  address: "",
};

export function readDetails(profile: Profile): FoodDetails {
  return {
    diet: profile.diet,
    allergens: profile.allergens.filter((allergen) => LISTED.has(allergen)),
    others: profile.allergens.filter((allergen) => !LISTED.has(allergen)).join(", "),
    budget: String(profile.budget),
    city: profile.city,
    address: profile.address,
  };
}

export function toRequest(details: FoodDetails) {
  const others = details.others.split(",").map((other) => other.trim());
  return {
    diet: details.diet,
    allergens: [...details.allergens, ...others.filter(Boolean)],
    budget: Number(details.budget),
    city: details.city,
    address: details.address.trim(),
  };
}
