const INDIAN = new Intl.NumberFormat("en-IN");

/** Write a price the Indian way, such as ₹2,720 and ₹1,00,000. */
export const rupees = (amount: number) => `₹${INDIAN.format(amount)}`;
